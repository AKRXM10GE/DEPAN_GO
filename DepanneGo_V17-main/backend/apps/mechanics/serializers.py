from rest_framework import serializers

from .models import MechanicProfile


class MechanicProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.id", read_only=True)

    class Meta:
        model = MechanicProfile
        fields = (
            "id",
            "user_id",
            "business_name",
            "specialty",
            "experience_years",
            "description",
            "phone",
            "commune",
            "city",
            "address",
            "latitude",
            "longitude",
            "base_price",
            "is_available",
            "is_online",
            "approval_status",
            "rating_average",
            "total_reviews",
            "allows_direct_request",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "user_id",
            "approval_status",
            "rating_average",
            "total_reviews",
            "allows_direct_request",
            "created_at",
            "updated_at",
        )


class MechanicPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = MechanicProfile
        fields = (
            "id",
            "business_name",
            "specialty",
            "experience_years",
            "description",
            "phone",
            "commune",
            "city",
            "address",
            "latitude",
            "longitude",
            "base_price",
            "is_available",
            "is_online",
            "rating_average",
            "total_reviews",
            "allows_direct_request",
            "created_at",
        )
        read_only_fields = fields
