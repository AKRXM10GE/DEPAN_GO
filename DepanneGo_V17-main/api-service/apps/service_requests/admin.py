from django.contrib import admin

from .models import ServiceRequest


@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = (
        "reference_code",
        "driver",
        "provider_type",
        "request_mode",
        "status",
        "price_dzd",
        "created_at",
    )
    list_filter = ("provider_type", "request_mode", "status", "problem_type")
    search_fields = (
        "reference_code",
        "driver__email",
        "depanneur__business_name",
        "mechanic__business_name",
    )
    readonly_fields = (
        "id",
        "reference_code",
        "created_at",
        "updated_at",
        "accepted_at",
        "completed_at",
        "cancelled_at",
    )
