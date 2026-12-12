import uuid

from django.db import models
from django.db.models import Q
from django.utils import timezone

from .choices import NotificationType


class Notification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient_id = models.UUIDField(db_index=True)
    notification_type = models.CharField(
        max_length=40,
        choices=NotificationType.choices,
    )
    title = models.CharField(max_length=255)
    message = models.TextField()
    service_request_id = models.UUIDField(null=True, blank=True, db_index=True)
    related_message_id = models.UUIDField(null=True, blank=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications_notification"
        ordering = ["-created_at"]
        verbose_name = "notification"
        verbose_name_plural = "notifications"
        indexes = [
            models.Index(fields=["recipient_id"]),
            models.Index(fields=["recipient_id", "is_read"]),
            models.Index(fields=["recipient_id", "-created_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["recipient_id", "notification_type", "related_message_id"],
                condition=Q(related_message_id__isnull=False),
                name="unique_notification_per_message",
            ),
        ]

    def __str__(self):
        return f"Notification({self.notification_type} -> {self.recipient_id})"


class ProcessedEvent(models.Model):
    event_id = models.UUIDField(primary_key=True)
    routing_key = models.CharField(max_length=100, db_index=True)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications_processed_event"
        ordering = ["-processed_at"]

    def __str__(self):
        return f"ProcessedEvent({self.routing_key} {self.event_id})"


class ConsumerHeartbeat(models.Model):
    consumer_name = models.CharField(max_length=100, primary_key=True)
    queue_name = models.CharField(max_length=120)
    status = models.CharField(max_length=32, default="starting")
    messages_processed = models.PositiveBigIntegerField(default=0)
    restarts = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True, default="")
    last_heartbeat_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "notifications_consumer_heartbeat"
