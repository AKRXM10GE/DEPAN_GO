from rest_framework import serializers

from .choices import MAX_MESSAGE_LENGTH
from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    sender_id = serializers.UUIDField(source="sender.id", read_only=True)
    sender_name = serializers.CharField(source="sender.full_name", read_only=True)
    sender_role = serializers.CharField(source="sender.role", read_only=True)

    class Meta:
        model = Message
        fields = (
            "id",
            "conversation",
            "sender_id",
            "sender_name",
            "sender_role",
            "content",
            "is_read",
            "read_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class MessageCreateSerializer(serializers.Serializer):
    content = serializers.CharField(
        max_length=MAX_MESSAGE_LENGTH,
        trim_whitespace=True,
        allow_blank=False,
    )


class ConversationSerializer(serializers.ModelSerializer):
    service_request_id = serializers.UUIDField(
        source="service_request.id", read_only=True
    )
    reference_code = serializers.CharField(
        source="service_request.reference_code", read_only=True
    )
    driver_id = serializers.UUIDField(source="driver.id", read_only=True)
    driver_name = serializers.CharField(source="driver.full_name", read_only=True)
    provider_id = serializers.UUIDField(source="provider.id", read_only=True)
    provider_name = serializers.CharField(source="provider.full_name", read_only=True)
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = (
            "id",
            "service_request_id",
            "reference_code",
            "driver_id",
            "driver_name",
            "provider_id",
            "provider_name",
            "is_active",
            "unread_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_unread_count(self, obj):
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return 0
        if hasattr(obj, "_prefetched_objects_cache") and "messages" in obj._prefetched_objects_cache:
            return sum(
                1
                for m in obj.messages.all()
                if not m.is_read and m.sender_id != request.user.id
            )
        return obj.messages.filter(is_read=False).exclude(sender=request.user).count()
