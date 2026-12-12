from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsMechanic
from apps.common.choices import ApprovalStatus

from .models import MechanicProfile
from .serializers import MechanicProfileSerializer, MechanicPublicSerializer


class MechanicMeView(APIView):
    permission_classes = [IsMechanic]

    def _get_profile(self, user):
        profile, _ = MechanicProfile.objects.get_or_create(user=user)
        return profile

    def get(self, request):
        profile = self._get_profile(request.user)
        serializer = MechanicProfileSerializer(profile)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request):
        profile = self._get_profile(request.user)
        serializer = MechanicProfileSerializer(
            profile,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


class MechanicPublicListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = MechanicPublicSerializer

    def get_queryset(self):
        return MechanicProfile.objects.filter(
            approval_status=ApprovalStatus.APPROVED,
            user__is_active=True,
        )


class MechanicPublicDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = MechanicPublicSerializer
    lookup_field = "id"

    def get_queryset(self):
        return MechanicProfile.objects.filter(
            approval_status=ApprovalStatus.APPROVED,
            user__is_active=True,
        )
