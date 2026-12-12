from rest_framework import serializers

from .models import DriverProfile


class DriverProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.id", read_only=True)

    class Meta:
        model = DriverProfile
        fields = (
            "id",
            "user_id",
            "vehicle_type",
            "vehicle_brand",
            "vehicle_model",
            "vehicle_year",
            "vehicle_registration",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user_id", "created_at", "updated_at")
