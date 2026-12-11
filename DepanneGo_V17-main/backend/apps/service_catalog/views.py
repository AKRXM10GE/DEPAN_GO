from rest_framework import generics
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny

from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.mechanics.models import MechanicProfile

from .models import ProviderService, ServiceItem
from .serializers import ProviderServiceSerializer, ServiceItemSerializer


class ServiceItemListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ServiceItemSerializer

    def get_queryset(self):
        return ServiceItem.objects.filter(is_active=True)


class ServiceItemDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = ServiceItemSerializer
    lookup_field = "id"

    def get_queryset(self):
        return ServiceItem.objects.filter(is_active=True)


class ProviderServiceListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ProviderServiceSerializer

    def get_queryset(self):
        provider_id = self.kwargs["provider_id"]

        depanneur = DepanneurProfile.objects.filter(
            id=provider_id,
            approval_status=ApprovalStatus.APPROVED,
            user__is_active=True,
        ).first()
        if depanneur is not None:
            return ProviderService.objects.select_related("service").filter(
                depanneur=depanneur,
                is_available=True,
                service__is_active=True,
            )

        mechanic = MechanicProfile.objects.filter(
            id=provider_id,
            approval_status=ApprovalStatus.APPROVED,
            user__is_active=True,
        ).first()
        if mechanic is not None:
            return ProviderService.objects.select_related("service").filter(
                mechanic=mechanic,
                is_available=True,
                service__is_active=True,
            )

        raise NotFound("Approved provider not found.")
