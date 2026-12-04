from pathlib import Path

from django.conf import settings
from django.core.mail import EmailMessage
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone

from app.models import PackCode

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


class Command(BaseCommand):
    help = (
        "Export daily pack-code usage to Excel "
        "(codes used per day + running total). "
        "Optionally email the file to report recipients "
        "(separate from user video emails)."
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

        # Daily counts from used_at (Asia/Karachi via USE_TZ)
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

        # Summary row
        ws.append([])
        ws.append(["Total pack codes used (all time)", running_total])
        ws[f"A{ws.max_row}"].font = Font(bold=True)

        # Also note pool size
        pool_total = PackCode.objects.count()
        unused = PackCode.objects.filter(is_used=False).count()
        generated_at = timezone.localtime().strftime("%Y-%m-%d %H:%M:%S %Z")
        ws.append([f"Generated at {generated_at}"])
        ws.append([f"Pack code pool size: {pool_total} | Still unused: {unused}"])

        ws.column_dimensions["A"].width = 48
        ws.column_dimensions["B"].width = 28
        ws.column_dimensions["C"].width = 24

        wb.save(out_path)

        self.stdout.write(
            self.style.SUCCESS(
                f"Wrote {out_path} "
                f"(days={day_count}, total_used={running_total})"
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

        report_date = timezone.localtime().strftime("%Y-%m-%d")
        subject = f"Pack codes daily report — {report_date}"
        body = (
            "Attached is the daily pack-code usage report.\n\n"
            f"Generated at: {generated_at}\n"
            f"Total pack codes used (all time): {running_total}\n"
            f"Pool size: {pool_total} | Still unused: {unused}\n"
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
