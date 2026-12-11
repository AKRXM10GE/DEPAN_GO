from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin
from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.mechanics.models import MechanicProfile

from .serializers import PendingProfessionalSerializer


def _serialize_professional(profile, provider_type):
    profile.provider_type = provider_type
    return PendingProfessionalSerializer(profile).data


def _get_professional_by_id(professional_id):
    depanneur = (
        DepanneurProfile.objects.select_related("user")
        .filter(id=professional_id)
        .first()
    )
    if depanneur is not None:
        return depanneur, "DEPANNEUR"

    mechanic = (
        MechanicProfile.objects.select_related("user")
        .filter(id=professional_id)
        .first()
    )
    if mechanic is not None:
        return mechanic, "MECHANIC"

    raise NotFound("Professional profile not found.")


class PendingProfessionalsListView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        pending_depanneurs = DepanneurProfile.objects.select_related("user").filter(
            approval_status=ApprovalStatus.PENDING
        )
        pending_mechanics = MechanicProfile.objects.select_related("user").filter(
            approval_status=ApprovalStatus.PENDING
        )

        items = [
            _serialize_professional(profile, "DEPANNEUR")
            for profile in pending_depanneurs
        ] + [
            _serialize_professional(profile, "MECHANIC")
            for profile in pending_mechanics
        ]
        items.sort(key=lambda item: item["created_at"], reverse=True)

        return Response(
            {
                "count": len(items),
                "results": items,
            },
            status=status.HTTP_200_OK,
        )


class BaseProfessionalStatusActionView(APIView):
    permission_classes = [IsAdmin]
    target_status = None

    def post(self, request, id):
        profile, provider_type = _get_professional_by_id(id)
        profile.approval_status = self.target_status
        profile.save(update_fields=["approval_status", "updated_at"])
        return Response(
            _serialize_professional(profile, provider_type),
            status=status.HTTP_200_OK,
        )


class ApproveProfessionalView(BaseProfessionalStatusActionView):
    target_status = ApprovalStatus.APPROVED


class RejectProfessionalView(BaseProfessionalStatusActionView):
    target_status = ApprovalStatus.REJECTED


class SuspendProfessionalView(BaseProfessionalStatusActionView):
    target_status = ApprovalStatus.SUSPENDED
