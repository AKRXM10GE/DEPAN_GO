"""Idempotent event handler registry for api-service domain events."""
import uuid

from django.db import IntegrityError, transaction

from apps.accounts.replica import sync_user_replica_from_event

from .models import ProcessedEvent

_EVENT_HANDLERS: dict = {}


def register_handler(routing_key: str, fn):
    _EVENT_HANDLERS[routing_key] = fn


def handle_event(routing_key: str, payload: dict) -> bool:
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


register_handler("user.registered", sync_user_replica_from_event)
register_handler("user.updated", sync_user_replica_from_event)
