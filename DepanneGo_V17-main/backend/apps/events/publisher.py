"""Transactional outbox publisher and relay helpers."""
import logging
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .broker import publish_to_rabbitmq
from .handlers import handle_event
from .models import OutboxEvent

logger = logging.getLogger(__name__)


def publish_domain_event(routing_key: str, payload: dict) -> OutboxEvent:
    """Persist an autonomous event in the Outbox inside the active transaction
    and schedule post-commit dispatch."""
    event_uuid = uuid.uuid4()
    enriched_payload = {
        **payload,
        "event_id": str(payload.get("event_id") or event_uuid),
        "event_type": routing_key,
        "occurred_at": payload.get("occurred_at") or timezone.now().isoformat(),
    }
    event = OutboxEvent.objects.create(
        id=uuid.UUID(str(enriched_payload["event_id"])),
        routing_key=routing_key,
        payload=enriched_payload,
        status=OutboxEvent.Status.PENDING,
    )
    transaction.on_commit(lambda eid=event.id: dispatch_outbox_event(eid))
    return event


def dispatch_outbox_event(event_id) -> bool:
    """Attempt immediate dispatch of a single OutboxEvent after commit or during relay.

    Never raises on RabbitMQ unavailability so HTTP endpoints stay resilient.
    """
    with transaction.atomic():
        event = (
            OutboxEvent.objects.select_for_update()
            .filter(id=event_id)
            .first()
        )
        if event is None or event.status == OutboxEvent.Status.PUBLISHED:
            return False

        if getattr(settings, "EVENTS_IN_PROCESS_DISPATCH", False):
            handle_event(event.routing_key, event.payload)
            event.attempts += 1
            event.status = OutboxEvent.Status.PUBLISHED
            event.published_at = timezone.now()
            event.last_error = ""
            event.save(
                update_fields=["attempts", "status", "published_at", "last_error"]
            )
            return True

        try:
            publish_to_rabbitmq(event.routing_key, event.payload)
        except Exception as exc:
            logger.warning(
                "RabbitMQ publish deferred to outbox relay for %s (%s): %s",
                event.routing_key,
                event.id,
                exc,
            )
            event.attempts += 1
            backoff_seconds = min(60, 2 ** min(event.attempts, 6))
            event.next_retry_at = timezone.now() + timedelta(seconds=backoff_seconds)
            event.last_error = str(exc)[:1000]
            event.status = OutboxEvent.Status.PENDING
            event.save(
                update_fields=["attempts", "next_retry_at", "last_error", "status"]
            )
            return False

        event.attempts += 1
        event.status = OutboxEvent.Status.PUBLISHED
        event.published_at = timezone.now()
        event.last_error = ""
        event.save(update_fields=["attempts", "status", "published_at", "last_error"])
        return True


def relay_pending_outbox_events(batch_size: int = 50) -> dict[str, int]:
    """Relay all due PENDING outbox events to RabbitMQ."""
    now = timezone.now()
    due_ids = list(
        OutboxEvent.objects.filter(
            status=OutboxEvent.Status.PENDING,
            next_retry_at__lte=now,
        )
        .order_by("created_at")
        .values_list("id", flat=True)[:batch_size]
    )

    published = 0
    failed = 0
    for event_id in due_ids:
        if dispatch_outbox_event(event_id):
            published += 1
        else:
            failed += 1

    return {
        "processed": len(due_ids),
        "published": published,
        "failed": failed,
    }
