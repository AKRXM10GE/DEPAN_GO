import uuid

from django.db import models
from django.utils import timezone


class OutboxEvent(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PUBLISHED = "PUBLISHED", "Published"
        FAILED = "FAILED", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    routing_key = models.CharField(max_length=100, db_index=True)
    payload = models.JSONField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    attempts = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True, default="")
    next_retry_at = models.DateTimeField(default=timezone.now, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "events_outbox_event"
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["status", "next_retry_at"]),
        ]

    def __str__(self):
        return f"OutboxEvent({self.routing_key} [{self.status}] {self.id})"


class ProcessedEvent(models.Model):
    event_id = models.UUIDField(primary_key=True)
    routing_key = models.CharField(max_length=100, db_index=True)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "events_processed_event"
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
        db_table = "events_consumer_heartbeat"
