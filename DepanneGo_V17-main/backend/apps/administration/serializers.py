from rest_framework import serializers


class PendingProfessionalSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    provider_type = serializers.CharField()
    user_id = serializers.UUIDField(source="user.id")
    email = serializers.EmailField(source="user.email")
    full_name = serializers.CharField(source="user.full_name")
    business_name = serializers.CharField()
    phone = serializers.CharField()
    city = serializers.CharField()
    commune = serializers.CharField()
    approval_status = serializers.CharField()
    created_at = serializers.DateTimeField()
