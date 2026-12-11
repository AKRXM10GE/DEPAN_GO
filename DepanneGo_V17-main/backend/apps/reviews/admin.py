from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "service_request",
        "driver",
        "provider_type",
        "rating",
        "created_at",
    )
    list_filter = ("provider_type", "rating")
    search_fields = (
        "service_request__reference_code",
        "driver__email",
        "comment",
    )
    readonly_fields = ("id", "created_at", "updated_at")
