from django.db import transaction
from django.utils import timezone

from .exceptions import AppError
from .models import PackCode


def claim_pack_code(code: str, order_id: str = "") -> PackCode:
    """
    Atomically mark an unused pack code as used.
    Raises AppError if invalid or already redeemed.
    """
    code = (code or "").strip()
    with transaction.atomic():
        updated = PackCode.objects.filter(code=code, is_used=False).update(
            is_used=True,
            used_at=timezone.now(),
            order_id=(order_id or "")[:42],
        )
        if updated == 1:
            return PackCode.objects.get(code=code)

    if PackCode.objects.filter(code=code, is_used=True).exists():
        raise AppError(
            400,
            "This pack code has already been used.",
            "PACK_CODE_USED",
        )
    raise AppError(400, "Invalid pack code.", "PACK_CODE_INVALID")


def attach_pack_code_user(code: str, user) -> None:
    PackCode.objects.filter(code=code).update(used_by=user)


def release_pack_code(code: str) -> None:
    """Undo a claim if video creation fails before the user is saved."""
    PackCode.objects.filter(code=code, is_used=True, used_by__isnull=True).update(
        is_used=False,
        used_at=None,
        order_id="",
    )
