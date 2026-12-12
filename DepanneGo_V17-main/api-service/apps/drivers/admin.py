from django.contrib import admin

from .models import DriverProfile


@admin.register(DriverProfile)
class DriverProfileAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "vehicle_type",
        "vehicle_brand",
        "vehicle_model",
        "vehicle_year",
        "vehicle_registration",
        "created_at",
    )
    search_fields = (
        "user__email",
        "user__full_name",
        "vehicle_brand",
        "vehicle_model",
        "vehicle_registration",
    )
    readonly_fields = ("id", "created_at", "updated_at")
