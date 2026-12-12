import uuid

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from apps.accounts.models import User

from .models import ProcessedEvent


def _parse_event_dt(payload: dict):
    raw = payload.get("updated_at") or payload.get("occurred_at")
    if not raw:
        return timezone.now()
    dt = parse_datetime(str(raw))
    if dt is None:
        return timezone.now()
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return dt


def handle_user_status_changed(payload: dict) -> bool:
    user_id = uuid.UUID(str(payload["user_id"]))
    is_active = bool(payload["is_active"])
    event_dt = _parse_event_dt(payload)

    user = User.objects.select_for_update().filter(id=user_id).first()
    if user is None:
        return False

    if user.status_updated_at is not None and event_dt < user.status_updated_at:
        return False

    user.is_active = is_active
    user.status_updated_at = event_dt
    user.save(update_fields=["is_active", "status_updated_at", "updated_at"])

    if not is_active:
        for outstanding in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=outstanding)
    return True


_HANDLERS = {
    "user.status_changed": handle_user_status_changed,
}


def process_domain_event(routing_key: str, payload: dict) -> bool:
    handler = _HANDLERS.get(routing_key)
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
