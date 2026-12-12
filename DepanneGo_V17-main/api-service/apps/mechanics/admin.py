from django.contrib import admin

from .models import MechanicProfile


@admin.register(MechanicProfile)
class MechanicProfileAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "business_name",
        "user",
        "specialty",
        "city",
        "commune",
        "approval_status",
        "is_available",
        "is_online",
        "created_at",
    )
    list_filter = ("approval_status", "is_available", "is_online", "city")
    search_fields = ("business_name", "specialty", "user__email", "phone", "city")
    readonly_fields = ("id", "rating_average", "total_reviews", "created_at", "updated_at")
