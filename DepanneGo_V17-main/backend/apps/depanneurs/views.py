from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsDepanneur
from apps.common.choices import ApprovalStatus

from .models import DepanneurProfile
from .serializers import DepanneurProfileSerializer, DepanneurPublicSerializer


class DepanneurMeView(APIView):
    permission_classes = [IsDepanneur]

    def _get_profile(self, user):
        profile, _ = DepanneurProfile.objects.get_or_create(user=user)
        return profile

    def get(self, request):
        profile = self._get_profile(request.user)
        serializer = DepanneurProfileSerializer(profile)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request):
        profile = self._get_profile(request.user)
        serializer = DepanneurProfileSerializer(
            profile,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


class DepanneurPublicListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = DepanneurPublicSerializer

    def get_queryset(self):
        return DepanneurProfile.objects.filter(
            approval_status=ApprovalStatus.APPROVED,
            user__is_active=True,
        )


class DepanneurPublicDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = DepanneurPublicSerializer
    lookup_field = "id"

    def get_queryset(self):
        return DepanneurProfile.objects.filter(
            approval_status=ApprovalStatus.APPROVED,
            user__is_active=True,
        )
