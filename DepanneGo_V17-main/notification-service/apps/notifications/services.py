import uuid

from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from .choices import NotificationType, RequestStatus
from .models import Notification, ProcessedEvent


def _to_uuid(value):
    if value is None or value == "":
        return None
    if isinstance(value, uuid.UUID):
        return value
    return uuid.UUID(str(value))


def create_notification(
    *,
    recipient_id,
    notification_type,
    title,
    message,
    service_request_id=None,
    related_message_id=None,
):
    recipient_uuid = _to_uuid(recipient_id)
    request_uuid = _to_uuid(service_request_id)
    message_uuid = _to_uuid(related_message_id)
    if recipient_uuid is None:
        return None

    if message_uuid is not None:
        existing = Notification.objects.filter(
            recipient_id=recipient_uuid,
            notification_type=notification_type,
            related_message_id=message_uuid,
        ).first()
        if existing is not None:
            return existing
    elif request_uuid is not None:
        dedupe_filter = {
            "recipient_id": recipient_uuid,
            "notification_type": notification_type,
            "service_request_id": request_uuid,
        }
        if notification_type == NotificationType.REQUEST_STATUS_UPDATED:
            dedupe_filter["message"] = message
        existing = Notification.objects.filter(**dedupe_filter).first()
        if existing is not None:
            return existing

    try:
        with transaction.atomic():
            return Notification.objects.create(
                recipient_id=recipient_uuid,
                notification_type=notification_type,
                title=title,
                message=message,
                service_request_id=request_uuid,
                related_message_id=message_uuid,
            )
    except IntegrityError:
        if message_uuid is not None:
            return Notification.objects.filter(
                recipient_id=recipient_uuid,
                notification_type=notification_type,
                related_message_id=message_uuid,
            ).first()
        raise


def handle_request_created_payload(payload: dict):
    provider_user_id = payload.get("provider_user_id")
    if not provider_user_id:
        return None
    return create_notification(
        recipient_id=provider_user_id,
        notification_type=NotificationType.REQUEST_CREATED,
        title="New Service Request",
        message=(
            f"You received a new {payload['request_mode']} request "
            f"({payload['reference_code']})."
        ),
        service_request_id=payload.get("request_id"),
    )


def handle_request_status_changed_payload(payload: dict):
    new_status = payload.get("new_status")
    reference_code = payload.get("reference_code")
    request_id = payload.get("request_id")
    driver_id = payload.get("driver_id")
    provider_user_id = payload.get("provider_user_id")

    if new_status == RequestStatus.ACCEPTED:
        return create_notification(
            recipient_id=driver_id,
            notification_type=NotificationType.REQUEST_ACCEPTED,
            title="Request Accepted",
            message=f"Your request {reference_code} has been accepted.",
            service_request_id=request_id,
        )

    if new_status == RequestStatus.REFUSED:
        return create_notification(
            recipient_id=driver_id,
            notification_type=NotificationType.REQUEST_REFUSED,
            title="Request Refused",
            message=f"Your request {reference_code} was refused.",
            service_request_id=request_id,
        )

    if new_status == RequestStatus.CANCELLED:
        if not provider_user_id:
            return None
        return create_notification(
            recipient_id=provider_user_id,
            notification_type=NotificationType.REQUEST_CANCELLED,
            title="Request Cancelled",
            message=f"Request {reference_code} was cancelled by the driver.",
            service_request_id=request_id,
        )

    return create_notification(
        recipient_id=driver_id,
        notification_type=NotificationType.REQUEST_STATUS_UPDATED,
        title="Request Status Updated",
        message=f"Request {reference_code} status is now {new_status}.",
        service_request_id=request_id,
    )


def handle_message_sent_payload(payload: dict):
    return create_notification(
        recipient_id=payload.get("recipient_id"),
        notification_type=NotificationType.NEW_MESSAGE,
        title="New Message",
        message=(
            f"New message from {payload.get('sender_name', 'User')} "
            f"on {payload.get('reference_code', '')}."
        ),
        service_request_id=payload.get("request_id"),
        related_message_id=payload.get("message_id"),
    )


_EVENT_HANDLERS = {
    "request.created": handle_request_created_payload,
    "request.status_changed": handle_request_status_changed_payload,
    "message.sent": handle_message_sent_payload,
}


def process_domain_event(routing_key: str, payload: dict) -> bool:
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


def mark_notification_read(*, notification, user):
    if str(notification.recipient_id) != str(user.id):
        raise PermissionDenied("You cannot modify another user's notification.")
    if not notification.is_read:
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=["is_read", "read_at"])
    return notification


def mark_all_notifications_read(*, user):
    now = timezone.now()
    return Notification.objects.filter(
        recipient_id=_to_uuid(user.id), is_read=False
    ).update(is_read=True, read_at=now)


def get_unread_notification_count(user):
    return Notification.objects.filter(
        recipient_id=_to_uuid(user.id), is_read=False
    ).count()


def get_notification_stats():
    stats = Notification.objects.aggregate(
        total_notifications=Count("id"),
        unread_notifications=Count("id", filter=Q(is_read=False)),
    )
    return {
        "total_notifications": stats["total_notifications"] or 0,
        "unread_notifications": stats["unread_notifications"] or 0,
    }
