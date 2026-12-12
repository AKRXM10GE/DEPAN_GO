from django.contrib import admin

from .models import OutboxEvent, ProcessedEvent


@admin.register(OutboxEvent)
class OutboxEventAdmin(admin.ModelAdmin):
    list_display = ("id", "routing_key", "status", "attempts", "created_at", "published_at")
    list_filter = ("status", "routing_key")
    readonly_fields = ("id", "created_at", "published_at")


@admin.register(ProcessedEvent)
class ProcessedEventAdmin(admin.ModelAdmin):
    list_display = ("event_id", "routing_key", "processed_at")
    list_filter = ("routing_key",)
    readonly_fields = ("event_id", "processed_at")
