from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from .choices import MAX_MESSAGE_LENGTH
from .models import Conversation, Message


def ensure_conversation_for_request(service_request):
    provider_user = service_request.assigned_provider_user
    if provider_user is None:
        raise ValidationError("ServiceRequest has no assigned provider user.")

    try:
        with transaction.atomic():
            conversation, _ = Conversation.objects.get_or_create(
                service_request=service_request,
                defaults={
                    "driver": service_request.driver,
                    "provider": provider_user,
                    "is_active": True,
                },
            )
            return conversation
    except IntegrityError:
        return Conversation.objects.get(service_request=service_request)


def send_message(*, conversation, sender, content):
    if sender.id not in (conversation.driver_id, conversation.provider_id):
        raise PermissionDenied("Only conversation participants can send messages.")

    if not conversation.is_active:
        raise ValidationError("This conversation is no longer active.")

    cleaned_content = (content or "").strip()
    if not cleaned_content:
        raise ValidationError({"content": "Message content cannot be empty."})
    if len(cleaned_content) > MAX_MESSAGE_LENGTH:
        raise ValidationError(
            {"content": f"Message content cannot exceed {MAX_MESSAGE_LENGTH} characters."}
        )

    with transaction.atomic():
        message = Message.objects.create(
            conversation=conversation,
            sender=sender,
            content=cleaned_content,
        )
        conversation.save(update_fields=["updated_at"])

        from apps.events.publisher import publish_domain_event

        recipient_id = (
            conversation.provider_id
            if sender.id == conversation.driver_id
            else conversation.driver_id
        )
        publish_domain_event(
            routing_key="message.sent",
            payload={
                "message_id": str(message.id),
                "conversation_id": str(conversation.id),
                "request_id": str(conversation.service_request_id),
                "reference_code": conversation.service_request.reference_code,
                "sender_id": str(sender.id),
                "sender_name": sender.full_name,
                "recipient_id": str(recipient_id),
            },
        )

    return message


def mark_conversation_messages_read(*, conversation, reader):
    if reader.id not in (conversation.driver_id, conversation.provider_id):
        raise PermissionDenied("Only conversation participants can mark messages as read.")

    now = timezone.now()
    updated_count = (
        Message.objects.filter(
            conversation=conversation,
            is_read=False,
        )
        .exclude(sender=reader)
        .update(is_read=True, read_at=now)
    )
    return updated_count


def mark_message_read(*, message, reader):
    conversation = message.conversation
    if reader.id not in (conversation.driver_id, conversation.provider_id):
        raise PermissionDenied("Only conversation participants can mark messages as read.")

    if message.sender_id == reader.id:
        raise ValidationError("You cannot mark your own sent message as read.")

    if not message.is_read:
        message.is_read = True
        message.read_at = timezone.now()
        message.save(update_fields=["is_read", "read_at", "updated_at"])
    return message


def get_unread_messages_queryset(user):
    return Message.objects.filter(
        Q(conversation__driver=user) | Q(conversation__provider=user),
        is_read=False,
    ).exclude(sender=user)


def get_total_unread_messages_count(user):
    return get_unread_messages_queryset(user).count()
