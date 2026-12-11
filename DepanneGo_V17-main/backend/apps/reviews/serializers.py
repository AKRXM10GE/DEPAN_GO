from rest_framework import serializers

from .choices import MAX_COMMENT_LENGTH, MAX_RATING, MIN_RATING
from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    service_request_id = serializers.UUIDField(
        source="service_request.id", read_only=True
    )
    reference_code = serializers.CharField(
        source="service_request.reference_code", read_only=True
    )
    driver_id = serializers.UUIDField(source="driver.id", read_only=True)
    driver_name = serializers.CharField(source="driver.full_name", read_only=True)
    provider_id = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = (
            "id",
            "service_request_id",
            "reference_code",
            "driver_id",
            "driver_name",
            "provider_type",
            "provider_id",
            "rating",
            "comment",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_provider_id(self, obj):
        if obj.depanneur_id:
            return str(obj.depanneur_id)
        if obj.mechanic_id:
            return str(obj.mechanic_id)
        return None


class ReviewCreateSerializer(serializers.Serializer):
    service_request_id = serializers.UUIDField()
    rating = serializers.IntegerField(min_value=MIN_RATING, max_value=MAX_RATING)
    comment = serializers.CharField(
        max_length=MAX_COMMENT_LENGTH,
        required=False,
        allow_blank=True,
        default="",
    )
