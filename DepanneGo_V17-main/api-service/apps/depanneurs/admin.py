from django.contrib import admin

from .models import DepanneurProfile


@admin.register(DepanneurProfile)
class DepanneurProfileAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "business_name",
        "user",
        "city",
        "commune",
        "approval_status",
        "is_available",
        "is_online",
        "created_at",
    )
    list_filter = ("approval_status", "is_available", "is_online", "city")
    search_fields = ("business_name", "user__email", "phone", "city", "commune")
    readonly_fields = ("id", "rating_average", "total_reviews", "created_at", "updated_at")
