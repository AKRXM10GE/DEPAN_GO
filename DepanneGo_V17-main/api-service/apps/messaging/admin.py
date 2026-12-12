from django.contrib import admin

from .models import Conversation, Message


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "service_request",
        "driver",
        "provider",
        "is_active",
        "updated_at",
    )
    list_filter = ("is_active",)
    search_fields = (
        "service_request__reference_code",
        "driver__email",
        "provider__email",
    )
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "conversation",
        "sender",
        "is_read",
        "read_at",
        "created_at",
    )
    list_filter = ("is_read",)
    search_fields = ("conversation__service_request__reference_code", "sender__email", "content")
    readonly_fields = ("id", "created_at", "updated_at", "read_at")
