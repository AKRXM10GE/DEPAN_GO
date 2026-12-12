from rest_framework import serializers

from .models import ProviderService, ServiceItem


class ServiceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceItem
        fields = (
            "id",
            "name",
            "description",
            "category",
            "icon",
            "is_active",
            "created_at",
        )
        read_only_fields = ("id", "created_at")

    def validate_name(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("Service name is required.")
        qs = ServiceItem.objects.filter(name__iexact=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A service item with this name already exists.")
        return cleaned

    def validate_category(self, value):
        return (value or "").strip()

    def validate_icon(self, value):
        return (value or "").strip()

    def validate_description(self, value):
        return (value or "").strip()


class ProviderServiceSerializer(serializers.ModelSerializer):
    service = ServiceItemSerializer(read_only=True)
    provider_id = serializers.SerializerMethodField()

    class Meta:
        model = ProviderService
        fields = (
            "id",
            "provider_type",
            "provider_id",
            "service",
            "custom_price",
            "is_available",
            "created_at",
        )
        read_only_fields = fields

    def get_provider_id(self, obj):
        if obj.depanneur_id:
            return str(obj.depanneur_id)
        if obj.mechanic_id:
            return str(obj.mechanic_id)
        return None
