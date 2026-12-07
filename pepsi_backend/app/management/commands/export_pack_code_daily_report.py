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


def _format_local_dt(dt):
    if not dt:
        return ""
    return timezone.localtime(dt).strftime("%Y-%m-%d %H:%M:%S")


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


def _write_users_detail_sheet(wb):
    """All users who redeemed a pack code (all dates), with user created date."""
    rows = (
        PackCode.objects.filter(is_used=True, used_at__isnull=False)
        .select_related("used_by")
        .order_by("used_at")
    )

    order_ids = [pc.order_id for pc in rows if pc.order_id]
    jobs_by_order = {
        j.order_id: j for j in VideoJob.objects.filter(order_id__in=order_ids)
    }

    ws = wb.create_sheet("Users")
    headers = [
        "Date",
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
        created = _format_local_dt(user.created_at if user else None)
        ws.append(
            [
                created,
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
        "A": 20,
        "B": 10,
        "C": 16,
        "D": 32,
        "E": 16,
        "F": 12,
        "G": 50,
    }.items():
        ws.column_dimensions[col].width = width

    return count


class Command(BaseCommand):
    help = (
        "Export pack-code usage Excel with two sheets: "
        "daily totals + all user details (with created date). "
        "Optionally email the file (separate from user video emails)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            default="",
            help="Output .xlsx path (default: pepsi_backend/reports/pack_codes_daily_<timestamp>.xlsx)",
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
        user_rows = _write_users_detail_sheet(wb)
        wb.save(out_path)

        report_date = timezone.localtime().strftime("%Y-%m-%d")
        self.stdout.write(
            self.style.SUCCESS(
                f"Wrote {out_path} "
                f"(days={summary['day_count']}, total_used={summary['running_total']}, "
                f"users={user_rows})"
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

        subject = f"Pack codes daily report — {report_date}"
        body = (
            "Attached is the daily pack-code report "
            "(sheet 1: daily totals, sheet 2: all users with pack codes).\n\n"
            f"Report date: {report_date}\n"
            f"Generated at: {summary['generated_at']}\n"
            f"Total pack codes used (all time): {summary['running_total']}\n"
            f"User rows (all dates): {user_rows}\n"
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