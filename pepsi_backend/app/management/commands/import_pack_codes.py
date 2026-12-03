from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from app.models import PackCode

try:
    import openpyxl
except ImportError as exc:  # pragma: no cover
    openpyxl = None
    _OPENPYXL_ERR = exc
else:
    _OPENPYXL_ERR = None


class Command(BaseCommand):
    help = "Import unique 5-digit pack codes from the verified xlsx file."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            default="",
            help="Path to xlsx (default: pepsi_backend/data/20000_unique_5_digit_numbers_verified.xlsx)",
        )
        parser.add_argument(
            "--clear-unused",
            action="store_true",
            help="Delete unused pack codes before import (keeps already-used rows).",
        )

    def handle(self, *args, **options):
        if openpyxl is None:
            raise CommandError(f"openpyxl is required: {_OPENPYXL_ERR}")

        path = Path(options["file"]).expanduser() if options["file"] else (
            Path(settings.BASE_DIR) / "data" / "20000_unique_5_digit_numbers_verified.xlsx"
        )
        if not path.is_file():
            raise CommandError(f"File not found: {path}")

        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb.active
        codes = []
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if not row:
                continue
            raw = row[0]
            if i == 0 and str(raw).strip().lower().startswith("5-digit"):
                continue
            if raw is None:
                continue
            try:
                num = int(raw)
            except (TypeError, ValueError) as exc:
                raise CommandError(f"Invalid value on row {i + 1}: {raw!r}") from exc
            code = f"{num:05d}"
            if len(code) != 5:
                raise CommandError(f"Code must be 5 digits, got {code!r} on row {i + 1}")
            codes.append(code)
        wb.close()

        unique = list(dict.fromkeys(codes))
        self.stdout.write(f"Read {len(codes)} codes ({len(unique)} unique) from {path}")

        if options["clear_unused"]:
            deleted, _ = PackCode.objects.filter(is_used=False).delete()
            self.stdout.write(f"Cleared {deleted} unused pack codes")

        existing = set(PackCode.objects.filter(code__in=unique).values_list("code", flat=True))
        to_create = [PackCode(code=c) for c in unique if c not in existing]
        if not to_create:
            self.stdout.write(self.style.WARNING("No new codes to import."))
            return

        with transaction.atomic():
            PackCode.objects.bulk_create(to_create, batch_size=1000)

        self.stdout.write(
            self.style.SUCCESS(
                f"Imported {len(to_create)} new pack codes "
                f"(skipped {len(existing)} already present). "
                f"Total now: {PackCode.objects.count()}"
            )
        )
