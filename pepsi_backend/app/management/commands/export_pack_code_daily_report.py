from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings
from django.core.mail import EmailMessage
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone

from app.models import PackCode, VideoJob

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font
except ImportError as exc:  # pragma: no cover
    Workbook = None
    _OPENPYXL_ERR = exc
else:
    _OPENPYXL_ERR = None


def _parse_emails(raw: str) -> list[str]:
    return [x.strip() for x in (raw or "").split(",") if x.strip()]


def _write_daily_summary_sheet(wb, daily_rows):
    ws = wb.active
    ws.title = "Pack codes daily"

    headers = [
        "Date",
        "Pack codes used that day",
        "Total pack codes used",
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    running_total = 0
    day_count = 0
    for row in daily_rows:
        day = row["day"]
        count = int(row["used_count"] or 0)
        running_total += count
        day_count += 1
        day_str = day.isoformat() if hasattr(day, "isoformat") else str(day)
        ws.append([day_str, count, running_total])

    ws.append([])
    ws.append(["Total pack codes used (all time)", running_total])
    ws[f"A{ws.max_row}"].font = Font(bold=True)

    pool_total = PackCode.objects.count()
    unused = PackCode.objects.filter(is_used=False).count()
    generated_at = timezone.localtime().strftime("%Y-%m-%d %H:%M:%S %Z")
    ws.append([f"Generated at {generated_at}"])
    ws.append([f"Pack code pool size: {pool_total} | Still unused: {unused}"])

    ws.column_dimensions["A"].width = 48
    ws.column_dimensions["B"].width = 28
    ws.column_dimensions["C"].width = 24

    return {
        "day_count": day_count,
        "running_total": running_total,
        "pool_total": pool_total,
        "unused": unused,
        "generated_at": generated_at,
    }


def _write_users_today_sheet(wb, day):
    """Detail sheet for users who redeemed a pack code on `day` (local date)."""
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(datetime.combine(day, datetime.min.time()), tz)
    end = start + timedelta(days=1)

    rows = (
        PackCode.objects.filter(
            is_used=True,
            used_at__gte=start,
            used_at__lt=end,
        )
        .select_related("used_by")
        .order_by("used_at")
    )

    order_ids = [pc.order_id for pc in rows if pc.order_id]
    jobs_by_order = {
        j.order_id: j for j in VideoJob.objects.filter(order_id__in=order_ids)
    }

    ws = wb.create_sheet("Users today")
    headers = [
        "User ID",
        "Name",
        "Email",
        "Phone",
        "Pack code",
        "Video URL",
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    count = 0
    for pc in rows:
        user = pc.used_by
        job = jobs_by_order.get(pc.order_id) if pc.order_id else None
        ws.append(
            [
                user.id if user else "",
                user.name if user else "",
                user.email if user else "",
                user.phone if user else "",
                pc.code,
                job.video_url if job else "",
            ]
        )
        count += 1

    for col, width in {
        "A": 10,
        "B": 16,
        "C": 32,
        "D": 16,
        "E": 12,
        "F": 50,
    }.items():
        ws.column_dimensions[col].width = width

    return count


class Command(BaseCommand):
    help = (
        "Export pack-code usage Excel with two sheets: "
        "daily totals + today's user details. "
        "Optionally email the file (separate from user video emails)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            default="",
            help="Output .xlsx path (default: pepsi_backend/reports/pack_codes_daily_<timestamp>.xlsx)",
        )
        parser.add_argument(
            "--date",
            default="",
            help="Local date YYYY-MM-DD for the Users today sheet (default: today Asia/Karachi).",
        )
        parser.add_argument(
            "--emails",
            default="",
            help=(
                "Comma-separated report recipients. "
                "Overrides REPORT_EMAIL_RECIPIENTS env if set."
            ),
        )
        parser.add_argument(
            "--no-email",
            action="store_true",
            help="Only write the Excel file; do not send email.",
        )

    def handle(self, *args, **options):
        if Workbook is None:
            raise CommandError(f"openpyxl is required: {_OPENPYXL_ERR}")

        if options["date"]:
            try:
                detail_day = datetime.strptime(options["date"].strip(), "%Y-%m-%d").date()
            except ValueError as exc:
                raise CommandError("Use --date YYYY-MM-DD") from exc
        else:
            detail_day = timezone.localtime().date()

        daily_rows = (
            PackCode.objects.filter(is_used=True, used_at__isnull=False)
            .annotate(day=TruncDate("used_at"))
            .values("day")
            .annotate(used_count=Count("id"))
            .order_by("day")
        )

        report_dir = Path(settings.BASE_DIR) / "reports"
        report_dir.mkdir(parents=True, exist_ok=True)

        if options["output"]:
            out_path = Path(options["output"]).expanduser()
        else:
            stamp = timezone.localtime().strftime("%Y-%m-%d_%H%M%S")
            out_path = report_dir / f"pack_codes_daily_{stamp}.xlsx"

        out_path.parent.mkdir(parents=True, exist_ok=True)

        wb = Workbook()
        summary = _write_daily_summary_sheet(wb, daily_rows)
        users_today = _write_users_today_sheet(wb, detail_day)
        wb.save(out_path)

        self.stdout.write(
            self.style.SUCCESS(
                f"Wrote {out_path} "
                f"(days={summary['day_count']}, total_used={summary['running_total']}, "
                f"users_today={users_today}, detail_date={detail_day})"
            )
        )
        self.stdout.write(str(out_path.resolve()))

        if options["no_email"]:
            self.stdout.write("Skipped email (--no-email).")
            return

        recipients = _parse_emails(options["emails"]) or list(
            getattr(settings, "REPORT_EMAIL_RECIPIENTS", []) or []
        )
        if not recipients:
            self.stdout.write(
                self.style.WARNING(
                    "No report recipients. Pass --emails or set REPORT_EMAIL_RECIPIENTS."
                )
            )
            return

        if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
            raise CommandError(
                "EMAIL_HOST_USER / EMAIL_HOST_PASSWORD not configured for report email"
            )

        report_date = detail_day.isoformat()
        subject = f"Pack codes daily report — {report_date}"
        body = (
            "Attached is the daily pack-code report "
            "(sheet 1: daily totals, sheet 2: users for the day).\n\n"
            f"Detail date: {report_date}\n"
            f"Generated at: {summary['generated_at']}\n"
            f"Total pack codes used (all time): {summary['running_total']}\n"
            f"Users on detail date: {users_today}\n"
            f"Pool size: {summary['pool_total']} | Still unused: {summary['unused']}\n"
        )
        from_email = getattr(settings, "REPORT_FROM_EMAIL", None) or settings.DEFAULT_FROM_EMAIL

        msg = EmailMessage(
            subject=subject,
            body=body,
            from_email=from_email,
            to=recipients,
        )
        msg.attach(
            out_path.name,
            out_path.read_bytes(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        msg.send(fail_silently=False)

        self.stdout.write(
            self.style.SUCCESS(f"Report emailed to: {', '.join(recipients)}")
        )
