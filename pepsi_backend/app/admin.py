from django.contrib import admin

from .models import PackCode, User, VideoJob


@admin.register(PackCode)
class PackCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "is_used", "used_at", "order_id", "used_by", "created_at")
    list_filter = ("is_used",)
    search_fields = ("code", "order_id")
    readonly_fields = ("code", "is_used", "used_at", "used_by", "order_id", "created_at")

    def has_add_permission(self, request):
        return False


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "email",
        "phone",
        "pack_code",
        "privacy_consent",
        "marketing_opt_in",
        "age_confirmed",
        "consent_at",
        "created_at",
    )
    list_filter = ("privacy_consent", "marketing_opt_in", "age_confirmed")
    search_fields = ("email", "name", "phone", "pack_code")
    readonly_fields = (
        "name",
        "email",
        "phone",
        "pack_code",
        "city",
        "privacy_consent",
        "marketing_opt_in",
        "age_confirmed",
        "consent_at",
        "created_at",
    )

    def has_add_permission(self, request):
        return False


@admin.register(VideoJob)
class VideoJobAdmin(admin.ModelAdmin):
    list_display = ("order_id", "status", "email_sent", "created_at")
    search_fields = ("order_id",)
    list_filter = ("status", "email_sent")
    readonly_fields = (
        "user",
        "order_id",
        "video_id",
        "template_id",
        "vendor_id",
        "status",
        "video_url",
        "rejection_reason",
        "error_message",
        "email_sent",
        "email_sent_at",
        "email_error",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False
