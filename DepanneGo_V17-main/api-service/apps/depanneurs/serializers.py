from rest_framework import serializers

from .models import DepanneurProfile


class DepanneurProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.id", read_only=True)

    class Meta:
        model = DepanneurProfile
        fields = (
            "id",
            "user_id",
            "business_name",
            "phone",
            "description",
            "truck_type",
            "vehicle_description",
            "license_number",
            "commune",
            "city",
            "address",
            "latitude",
            "longitude",
            "price_per_km",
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
            "created_at",
            "updated_at",
        )


class DepanneurPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = DepanneurProfile
        fields = (
            "id",
            "business_name",
            "phone",
            "description",
            "truck_type",
            "vehicle_description",
            "commune",
            "city",
            "address",
            "latitude",
            "longitude",
            "price_per_km",
            "base_price",
            "is_available",
            "is_online",
            "rating_average",
            "total_reviews",
            "allows_direct_request",
            "created_at",
        )
        read_only_fields = fields
