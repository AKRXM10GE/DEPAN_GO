from rest_framework import generics
from rest_framework.exceptions import NotFound
from rest_framework.permissions import SAFE_METHODS, AllowAny

from apps.accounts.models import User
from apps.administration.permissions import IsStrictAdmin
from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.mechanics.models import MechanicProfile

from .models import ProviderService, ServiceItem
from .serializers import ProviderServiceSerializer, ServiceItemSerializer


class _ServiceItemAccessMixin:
    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [AllowAny()]
        return [IsStrictAdmin()]

    def get_queryset(self):
        user = getattr(self.request, "user", None)
        if (
            user is not None
            and user.is_authenticated
            and user.is_active
            and user.role == User.Role.ADMIN
        ):
            return ServiceItem.objects.all()
        return ServiceItem.objects.filter(is_active=True)


class ServiceItemListView(_ServiceItemAccessMixin, generics.ListCreateAPIView):
    serializer_class = ServiceItemSerializer


class ServiceItemDetailView(_ServiceItemAccessMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ServiceItemSerializer
    lookup_field = "id"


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
