"""Idempotent event handlers that rely solely on the autonomous message payload."""
import uuid

from django.db import IntegrityError, transaction

from apps.notifications.services import (
    handle_message_sent_payload,
    handle_request_created_payload,
    handle_request_status_changed_payload,
)

from .models import ProcessedEvent

_EVENT_HANDLERS = {
    "request.created": handle_request_created_payload,
    "request.status_changed": handle_request_status_changed_payload,
    "message.sent": handle_message_sent_payload,
}


def handle_event(routing_key: str, payload: dict) -> bool:
    """Process an incoming domain event idempotently using `event_id`.

    Returns True if newly processed, False if already processed (duplicate) or unhandled.
    """
    handler = _EVENT_HANDLERS.get(routing_key)
    if handler is None:
        return False

    raw_event_id = payload.get("event_id")
    if not raw_event_id:
        raise ValueError("Missing required 'event_id' in domain event payload.")
    event_uuid = uuid.UUID(str(raw_event_id))

    with transaction.atomic():
        if ProcessedEvent.objects.filter(event_id=event_uuid).exists():
            return False
        try:
            with transaction.atomic():
                ProcessedEvent.objects.create(
                    event_id=event_uuid,
                    routing_key=routing_key,
                )
        except IntegrityError:
            return False

        handler(payload)
        return True
