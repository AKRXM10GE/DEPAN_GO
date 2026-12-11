from django.contrib import admin

from .models import AdminAuditLog


@admin.register(AdminAuditLog)
class AdminAuditLogAdmin(admin.ModelAdmin):
    list_display = ("id", "action", "admin", "target_type", "target_id", "created_at")
    list_filter = ("action", "target_type")
    search_fields = ("admin__email", "reason")
    readonly_fields = (
        "id",
        "admin",
        "action",
        "target_type",
        "target_id",
        "reason",
        "metadata",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
