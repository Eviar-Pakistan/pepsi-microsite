from django.db import models


class PackCode(models.Model):
    """Pre-issued 5-digit pack codes. UNIQUE index on code for fast lookup."""

    code = models.CharField(max_length=5, unique=True, db_index=True)
    is_used = models.BooleanField(default=False, db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)
    used_by = models.ForeignKey(
        "User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="redeemed_pack_codes",
    )
    order_id = models.CharField(max_length=42, blank=True, default="", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["code", "is_used"], name="packcode_code_used_idx"),
        ]

    def __str__(self):
        return self.code


class User(models.Model):
    # Single given name for TrueFan / form (max 10, no spaces)
    name = models.CharField(max_length=10)
    email = models.EmailField(max_length=254)
    phone = models.CharField(max_length=20, blank=True, default="")
    pack_code = models.CharField(max_length=64, blank=True, default="")
    # Kept for older rows; no longer collected on the form
    city = models.CharField(max_length=80, blank=True, default="")
    privacy_consent = models.BooleanField(default=False)
    marketing_opt_in = models.BooleanField(default=False)
    age_confirmed = models.BooleanField(default=False)
    consent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


class VideoJob(models.Model):
    STATUS_CHOICES = [
        ("queued", "queued"),
        ("processing", "processing"),
        ("validating", "validating"),
        ("success", "success"),
        ("rejected", "rejected"),
        ("failed", "failed"),
        ("timeout", "timeout"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="jobs")
    order_id = models.CharField(max_length=42, unique=True, db_index=True)
    video_id = models.CharField(max_length=64, blank=True, default="")
    template_id = models.CharField(max_length=64)
    vendor_id = models.CharField(max_length=16)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="queued", db_index=True)
    video_url = models.CharField(max_length=2048, blank=True, default="")
    rejection_reason = models.CharField(max_length=64, blank=True, default="")
    error_message = models.CharField(max_length=300, blank=True, default="")
    email_sent = models.BooleanField(default=False, db_index=True)
    email_sent_at = models.DateTimeField(null=True, blank=True)
    email_error = models.CharField(max_length=300, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.order_id
