from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from apps.service_requests.choices import RequestStatus

from .choices import NotificationType
from .models import Notification


def create_notification(
    *,
    recipient,
    notification_type,
    title,
    message,
    service_request=None,
    related_message=None,
):
    if recipient is None:
        return None

    if related_message is not None:
        existing = Notification.objects.filter(
            recipient=recipient,
            notification_type=notification_type,
            related_message=related_message,
        ).first()
        if existing is not None:
            return existing
    elif service_request is not None:
        dedupe_filter = {
            "recipient": recipient,
            "notification_type": notification_type,
            "service_request": service_request,
        }
        if notification_type == NotificationType.REQUEST_STATUS_UPDATED:
            dedupe_filter["message"] = message
        existing = Notification.objects.filter(**dedupe_filter).first()
        if existing is not None:
            return existing

    try:
        with transaction.atomic():
            return Notification.objects.create(
                recipient=recipient,
                notification_type=notification_type,
                title=title,
                message=message,
                service_request=service_request,
                related_message=related_message,
            )
    except IntegrityError:
        if related_message is not None:
            return Notification.objects.filter(
                recipient=recipient,
                notification_type=notification_type,
                related_message=related_message,
            ).first()
        raise


def notify_request_created(service_request):
    provider_user = service_request.assigned_provider_user
    if provider_user is None:
        return None
    return create_notification(
        recipient=provider_user,
        notification_type=NotificationType.REQUEST_CREATED,
        title="New Service Request",
        message=(
            f"You received a new {service_request.request_mode} request "
            f"({service_request.reference_code})."
        ),
        service_request=service_request,
    )


def notify_request_status_changed(service_request, new_status):
    if new_status == RequestStatus.ACCEPTED:
        return create_notification(
            recipient=service_request.driver,
            notification_type=NotificationType.REQUEST_ACCEPTED,
            title="Request Accepted",
            message=f"Your request {service_request.reference_code} has been accepted.",
            service_request=service_request,
        )

    if new_status == RequestStatus.REFUSED:
        return create_notification(
            recipient=service_request.driver,
            notification_type=NotificationType.REQUEST_REFUSED,
            title="Request Refused",
            message=f"Your request {service_request.reference_code} was refused.",
            service_request=service_request,
        )

    if new_status == RequestStatus.CANCELLED:
        provider_user = service_request.assigned_provider_user
        if provider_user is None:
            return None
        return create_notification(
            recipient=provider_user,
            notification_type=NotificationType.REQUEST_CANCELLED,
            title="Request Cancelled",
            message=f"Request {service_request.reference_code} was cancelled by the driver.",
            service_request=service_request,
        )

    return create_notification(
        recipient=service_request.driver,
        notification_type=NotificationType.REQUEST_STATUS_UPDATED,
        title="Request Status Updated",
        message=(
            f"Request {service_request.reference_code} status is now {new_status}."
        ),
        service_request=service_request,
    )


def notify_new_message(message):
    conversation = message.conversation
    if message.sender_id == conversation.driver_id:
        recipient = conversation.provider
    else:
        recipient = conversation.driver

    return create_notification(
        recipient=recipient,
        notification_type=NotificationType.NEW_MESSAGE,
        title="New Message",
        message=(
            f"New message from {message.sender.full_name} "
            f"on {conversation.service_request.reference_code}."
        ),
        service_request=conversation.service_request,
        related_message=message,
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
