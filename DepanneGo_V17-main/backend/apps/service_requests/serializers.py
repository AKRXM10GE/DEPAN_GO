from rest_framework import serializers

from .choices import ProblemType, ProviderType, RequestStatus
from .models import ServiceRequest


class ServiceRequestSerializer(serializers.ModelSerializer):
    driver_id = serializers.UUIDField(source="driver.id", read_only=True)
    provider_id = serializers.SerializerMethodField()
    provider_name = serializers.SerializerMethodField()

    class Meta:
        model = ServiceRequest
        fields = (
            "id",
            "reference_code",
            "driver_id",
            "provider_type",
            "provider_id",
            "provider_name",
            "request_mode",
            "problem_type",
            "vehicle_label",
            "issue_description",
            "pickup_latitude",
            "pickup_longitude",
            "pickup_address",
            "price_dzd",
            "status",
            "diagnostic_note",
            "created_at",
            "updated_at",
            "accepted_at",
            "completed_at",
            "cancelled_at",
        )
        read_only_fields = fields

    def get_provider_id(self, obj):
        if obj.depanneur_id:
            return str(obj.depanneur_id)
        if obj.mechanic_id:
            return str(obj.mechanic_id)
        return None

    def get_provider_name(self, obj):
        provider = obj.assigned_provider
        if provider is None:
            return ""
        return provider.business_name or provider.user.full_name


class ServiceRequestCreateSerializer(serializers.Serializer):
    provider_type = serializers.ChoiceField(choices=ProviderType.choices)
    provider_id = serializers.UUIDField()
    problem_type = serializers.ChoiceField(
        choices=ProblemType.choices,
        default=ProblemType.OTHER,
    )
    vehicle_label = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    issue_description = serializers.CharField(
        required=False, allow_blank=True, default=""
    )
    pickup_latitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=-90,
        max_value=90,
    )
    pickup_longitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=-180,
        max_value=180,
    )
    pickup_address = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )


class RequestStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=RequestStatus.choices)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class DiagnosticNoteSerializer(serializers.Serializer):
    diagnostic_note = serializers.CharField(allow_blank=True)
