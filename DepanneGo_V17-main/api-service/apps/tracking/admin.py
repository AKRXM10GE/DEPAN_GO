from django.contrib import admin

from .models import GpsLocation, TrackingEvent


@admin.register(TrackingEvent)
class TrackingEventAdmin(admin.ModelAdmin):
    list_display = ("id", "service_request", "step_index", "step_label", "created_at")
    list_filter = ("step_label",)
    search_fields = ("service_request__reference_code", "step_label", "note")
    readonly_fields = ("id", "service_request", "step_index", "step_label", "note", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(GpsLocation)
class GpsLocationAdmin(admin.ModelAdmin):
    list_display = ("id", "service_request", "user", "latitude", "longitude", "recorded_at")
    search_fields = ("service_request__reference_code", "user__email")
    readonly_fields = ("id", "user", "service_request", "latitude", "longitude", "recorded_at")
