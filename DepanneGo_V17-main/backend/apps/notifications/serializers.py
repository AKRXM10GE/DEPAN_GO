from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    service_request_id = serializers.UUIDField(
        source="service_request.id", read_only=True, allow_null=True
    )
    related_message_id = serializers.UUIDField(
        source="related_message.id", read_only=True, allow_null=True
    )

    class Meta:
        model = Notification
        fields = (
            "id",
            "notification_type",
            "title",
            "message",
            "service_request_id",
            "related_message_id",
            "is_read",
            "read_at",
            "created_at",
        )
        read_only_fields = fields
