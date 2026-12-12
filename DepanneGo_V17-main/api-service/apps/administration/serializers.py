from rest_framework import serializers

from apps.accounts.models import User
from apps.depanneurs.models import DepanneurProfile
from apps.drivers.models import DriverProfile
from apps.mechanics.models import MechanicProfile
from apps.reviews.models import Review
from apps.service_requests.models import ServiceRequest
from apps.tracking.serializers import TrackingEventSerializer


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
    is_active = serializers.BooleanField(source="user.is_active")
    is_available = serializers.BooleanField()
    is_online = serializers.BooleanField()
    rating_average = serializers.DecimalField(max_digits=3, decimal_places=2)
    total_reviews = serializers.IntegerField()
    created_at = serializers.DateTimeField()


class AdminProfessionalDetailSerializer(PendingProfessionalSerializer):
    description = serializers.CharField()
    address = serializers.CharField()
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6, allow_null=True)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6, allow_null=True)
    base_price = serializers.DecimalField(max_digits=10, decimal_places=2)
    allows_direct_request = serializers.BooleanField()
    updated_at = serializers.DateTimeField()


class AdminUserListSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "phone",
            "role",
            "is_active",
            "date_joined",
            "updated_at",
        )
        read_only_fields = fields


class AdminUserDetailSerializer(AdminUserListSerializer):
    profile = serializers.SerializerMethodField()

    class Meta(AdminUserListSerializer.Meta):
        fields = AdminUserListSerializer.Meta.fields + ("avatar", "profile")
        read_only_fields = fields

    def get_profile(self, obj):
        if obj.role == User.Role.DRIVER:
            profile = DriverProfile.objects.filter(user=obj).first()
            if profile is None:
                return None
            return {
                "id": str(profile.id),
                "vehicle_type": profile.vehicle_type,
                "vehicle_brand": profile.vehicle_brand,
                "vehicle_model": profile.vehicle_model,
                "vehicle_year": profile.vehicle_year,
                "vehicle_registration": profile.vehicle_registration,
            }
        if obj.role == User.Role.DEPANNEUR:
            profile = DepanneurProfile.objects.filter(user=obj).first()
            if profile is None:
                return None
            return {
                "id": str(profile.id),
                "business_name": profile.business_name,
                "phone": profile.phone,
                "city": profile.city,
                "approval_status": profile.approval_status,
                "rating_average": str(profile.rating_average),
                "total_reviews": profile.total_reviews,
            }
        if obj.role == User.Role.MECHANIC:
            profile = MechanicProfile.objects.filter(user=obj).first()
            if profile is None:
                return None
            return {
                "id": str(profile.id),
                "business_name": profile.business_name,
                "specialty": profile.specialty,
                "phone": profile.phone,
                "city": profile.city,
                "approval_status": profile.approval_status,
                "rating_average": str(profile.rating_average),
                "total_reviews": profile.total_reviews,
            }
        return None


class AdminUserStatusUpdateSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class AdminServiceRequestListSerializer(serializers.ModelSerializer):
    driver_id = serializers.UUIDField(source="driver.id", read_only=True)
    driver_email = serializers.EmailField(source="driver.email", read_only=True)
    driver_name = serializers.CharField(source="driver.full_name", read_only=True)
    provider_id = serializers.SerializerMethodField()
    provider_name = serializers.SerializerMethodField()

    class Meta:
        model = ServiceRequest
        fields = (
            "id",
            "reference_code",
            "driver_id",
            "driver_email",
            "driver_name",
            "provider_type",
            "provider_id",
            "provider_name",
            "request_mode",
            "problem_type",
            "price_dzd",
            "status",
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

    def get_provider_name(self, obj):
        provider = obj.assigned_provider
        if provider is None:
            return ""
        return provider.business_name or provider.user.full_name


class AdminServiceRequestDetailSerializer(AdminServiceRequestListSerializer):
    tracking_timeline = TrackingEventSerializer(
        source="tracking_events", many=True, read_only=True
    )

    class Meta(AdminServiceRequestListSerializer.Meta):
        fields = AdminServiceRequestListSerializer.Meta.fields + (
            "vehicle_label",
            "issue_description",
            "pickup_latitude",
            "pickup_longitude",
            "pickup_address",
            "diagnostic_note",
            "accepted_at",
            "completed_at",
            "cancelled_at",
            "tracking_timeline",
        )
        read_only_fields = fields


class AdminReviewSerializer(serializers.ModelSerializer):
    service_request_id = serializers.UUIDField(
        source="service_request.id", read_only=True
    )
    reference_code = serializers.CharField(
        source="service_request.reference_code", read_only=True
    )
    driver_id = serializers.UUIDField(source="driver.id", read_only=True)
    driver_email = serializers.EmailField(source="driver.email", read_only=True)
    provider_id = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = (
            "id",
            "service_request_id",
            "reference_code",
            "driver_id",
            "driver_email",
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
