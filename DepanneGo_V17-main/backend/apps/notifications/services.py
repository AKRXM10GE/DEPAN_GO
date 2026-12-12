from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from apps.service_requests.choices import RequestStatus

from .choices import NotificationType
from .models import Notification


def create_notification(
    *,
    recipient=None,
    recipient_id=None,
    notification_type,
    title,
    message,
    service_request=None,
    service_request_id=None,
    related_message=None,
    related_message_id=None,
):
    resolved_recipient_id = (
        recipient.id if recipient is not None else recipient_id
    )
    resolved_request_id = (
        service_request.id if service_request is not None else service_request_id
    )
    resolved_message_id = (
        related_message.id if related_message is not None else related_message_id
    )
    if resolved_recipient_id is None:
        return None

    if resolved_message_id is not None:
        existing = Notification.objects.filter(
            recipient_id=resolved_recipient_id,
            notification_type=notification_type,
            related_message_id=resolved_message_id,
        ).first()
        if existing is not None:
            return existing
    elif resolved_request_id is not None:
        dedupe_filter = {
            "recipient_id": resolved_recipient_id,
            "notification_type": notification_type,
            "service_request_id": resolved_request_id,
        }
        if notification_type == NotificationType.REQUEST_STATUS_UPDATED:
            dedupe_filter["message"] = message
        existing = Notification.objects.filter(**dedupe_filter).first()
        if existing is not None:
            return existing

    try:
        with transaction.atomic():
            return Notification.objects.create(
                recipient_id=resolved_recipient_id,
                notification_type=notification_type,
                title=title,
                message=message,
                service_request_id=resolved_request_id,
                related_message_id=resolved_message_id,
            )
    except IntegrityError:
        if resolved_message_id is not None:
            return Notification.objects.filter(
                recipient_id=resolved_recipient_id,
                notification_type=notification_type,
                related_message_id=resolved_message_id,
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


def notify_request_created(service_request):
    provider_user = service_request.assigned_provider_user
    if provider_user is None:
        return None
    return handle_request_created_payload(
        {
            "request_id": service_request.id,
            "reference_code": service_request.reference_code,
            "request_mode": service_request.request_mode,
            "driver_id": service_request.driver_id,
            "provider_user_id": provider_user.id,
            "new_status": service_request.status,
        }
    )


def notify_request_status_changed(service_request, new_status):
    provider_user = service_request.assigned_provider_user
    return handle_request_status_changed_payload(
        {
            "request_id": service_request.id,
            "reference_code": service_request.reference_code,
            "request_mode": service_request.request_mode,
            "driver_id": service_request.driver_id,
            "provider_user_id": provider_user.id if provider_user else None,
            "new_status": new_status,
        }
    )


def notify_new_message(message):
    conversation = message.conversation
    recipient_id = (
        conversation.provider_id
        if message.sender_id == conversation.driver_id
        else conversation.driver_id
    )
    return handle_message_sent_payload(
        {
            "message_id": message.id,
            "sender_id": message.sender_id,
            "sender_name": message.sender.full_name,
            "recipient_id": recipient_id,
            "request_id": conversation.service_request_id,
            "reference_code": conversation.service_request.reference_code,
        }
    )


def mark_notification_read(*, notification, user):
    if notification.recipient_id != user.id:
        raise PermissionDenied("You cannot modify another user's notification.")
    if not notification.is_read:
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=["is_read", "read_at"])
    return notification


def mark_all_notifications_read(*, user):
    now = timezone.now()
    return Notification.objects.filter(recipient=user, is_read=False).update(
        is_read=True, read_at=now
    )


def get_unread_notification_count(user):
    return Notification.objects.filter(recipient=user, is_read=False).count()
