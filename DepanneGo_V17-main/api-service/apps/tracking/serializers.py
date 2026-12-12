from rest_framework import serializers

from .models import GpsLocation, TrackingEvent


class TrackingEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrackingEvent
        fields = ("id", "step_index", "step_label", "note", "created_at")
        read_only_fields = fields


class GpsLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = GpsLocation
        fields = ("id", "user", "service_request", "latitude", "longitude", "recorded_at")
        read_only_fields = fields


class GpsLocationCreateSerializer(serializers.Serializer):
    latitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=-90,
        max_value=90,
    )
    longitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=-180,
        max_value=180,
    )


class TrackingSummarySerializer(serializers.Serializer):
    request_id = serializers.UUIDField()
    reference_code = serializers.CharField()
    current_status = serializers.CharField()
    current_step = serializers.IntegerField()
    timeline = TrackingEventSerializer(many=True)
    latest_provider_location = serializers.DictField(allow_null=True)
    latest_location_timestamp = serializers.DateTimeField(allow_null=True)
    diagnostic_note = serializers.CharField()
