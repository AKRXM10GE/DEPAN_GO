import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from .choices import MAX_MESSAGE_LENGTH


class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service_request = models.OneToOneField(
        "service_requests.ServiceRequest",
        on_delete=models.CASCADE,
        related_name="conversation",
    )
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="driver_conversations",
    )
    provider = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="provider_conversations",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "messaging_conversation"
        ordering = ["-updated_at"]
        verbose_name = "conversation"
        verbose_name_plural = "conversations"
        indexes = [
            models.Index(fields=["driver", "-updated_at"]),
            models.Index(fields=["provider", "-updated_at"]),
        ]

    def clean(self):
        super().clean()
        if self.service_request_id:
            if self.driver_id != self.service_request.driver_id:
                raise ValidationError(
                    {"driver": "Conversation driver must match ServiceRequest.driver."}
                )
            expected_provider = self.service_request.assigned_provider_user
            if expected_provider is None or self.provider_id != expected_provider.id:
                raise ValidationError(
                    {
                        "provider": (
                            "Conversation provider must match the assigned "
                            "ServiceRequest provider."
                        )
                    }
                )
        if self.driver_id and self.provider_id and self.driver_id == self.provider_id:
            raise ValidationError("Driver and provider cannot be the same user.")

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"Conversation({self.service_request.reference_code})"


class Message(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_messages",
    )
    content = models.TextField(max_length=MAX_MESSAGE_LENGTH)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "messaging_message"
        ordering = ["created_at"]
        verbose_name = "message"
        verbose_name_plural = "messages"
        indexes = [
            models.Index(fields=["conversation", "created_at"]),
            models.Index(fields=["conversation", "is_read", "sender"]),
        ]

    def clean(self):
        super().clean()
        if self.conversation_id and self.sender_id not in (
            self.conversation.driver_id,
            self.conversation.provider_id,
        ):
            raise ValidationError(
                {"sender": "Only conversation participants can send messages."}
            )
        cleaned = (self.content or "").strip()
        if not cleaned:
            raise ValidationError({"content": "Message content cannot be empty."})
        if len(cleaned) > MAX_MESSAGE_LENGTH:
            raise ValidationError(
                {
                    "content": (
                        f"Message content cannot exceed {MAX_MESSAGE_LENGTH} characters."
                    )
                }
            )
        self.content = cleaned

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"Message({self.sender_id} -> {self.conversation_id})"
