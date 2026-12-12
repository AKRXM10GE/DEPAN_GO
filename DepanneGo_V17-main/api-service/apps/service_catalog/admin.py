from django.contrib import admin

from .models import ProviderService, ServiceItem


@admin.register(ServiceItem)
class ServiceItemAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "category", "is_active", "created_at")
    list_filter = ("is_active", "category")
    search_fields = ("name", "category", "description")
    readonly_fields = ("id", "created_at")


@admin.register(ProviderService)
class ProviderServiceAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "provider_type",
        "depanneur",
        "mechanic",
        "service",
        "custom_price",
        "is_available",
        "created_at",
    )
    list_filter = ("provider_type", "is_available")
    search_fields = (
        "service__name",
        "depanneur__business_name",
        "mechanic__business_name",
    )
    readonly_fields = ("id", "created_at")
