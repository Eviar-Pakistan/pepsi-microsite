from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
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


def _format_local_dt(dt):
    if not dt:
        return ""
    return timezone.localtime(dt).strftime("%Y-%m-%d %H:%M:%S")


class Command(BaseCommand):
    help = (
        "Export all users who redeemed a pack code to Excel in reports/. "
        "Local use only — no email."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            default="",
            help="Output .xlsx path (default: pepsi_backend/reports/users_pack_codes_<timestamp>.xlsx)",
        )

    def handle(self, *args, **options):
        if Workbook is None:
            raise CommandError(f"openpyxl is required: {_OPENPYXL_ERR}")

        rows = (
            PackCode.objects.filter(is_used=True, used_at__isnull=False)
            .select_related("used_by")
            .order_by("used_at")
        )

        order_ids = [pc.order_id for pc in rows if pc.order_id]
        jobs_by_order = {
            j.order_id: j
            for j in VideoJob.objects.filter(order_id__in=order_ids)
        }

        report_dir = Path(settings.BASE_DIR) / "reports"
        report_dir.mkdir(parents=True, exist_ok=True)

        if options["output"]:
            out_path = Path(options["output"]).expanduser()
        else:
            stamp = timezone.localtime().strftime("%Y-%m-%d_%H%M%S")
            out_path = report_dir / f"users_pack_codes_{stamp}.xlsx"
        out_path.parent.mkdir(parents=True, exist_ok=True)

        wb = Workbook()
        ws = wb.active
        ws.title = "Users"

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
            ws.append(
                [
                    _format_local_dt(user.created_at if user else None),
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

        wb.save(out_path)
        self.stdout.write(
            self.style.SUCCESS(f"Wrote {out_path.resolve()} (rows={count})")
        )