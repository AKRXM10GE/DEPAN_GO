from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.service_requests.models import ServiceRequest

from .models import GpsLocation
from .serializers import (
    GpsLocationCreateSerializer,
    GpsLocationSerializer,
    TrackingSummarySerializer,
)
from .services import get_tracking_summary, record_provider_location


def _get_authorized_request(request_id, user):
    service_request = get_object_or_404(
        ServiceRequest.objects.select_related(
            "driver", "depanneur__user", "mechanic__user"
        ),
        id=request_id,
    )
    if (
        service_request.driver != user
        and service_request.assigned_provider_user != user
    ):
        raise PermissionDenied("You do not have permission to access this tracking data.")
    return service_request


class TrackingDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, request_id):
        service_request = _get_authorized_request(request_id, request.user)
        summary = get_tracking_summary(service_request)
        serializer = TrackingSummarySerializer(summary)
        return Response(serializer.data, status=status.HTTP_200_OK)


class TrackingLocationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, request_id):
        service_request = _get_authorized_request(request_id, request.user)
        serializer = GpsLocationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        location = record_provider_location(
            service_request=service_request,
            actor_user=request.user,
            latitude=serializer.validated_data["latitude"],
            longitude=serializer.validated_data["longitude"],
        )
        return Response(
            GpsLocationSerializer(location).data,
            status=status.HTTP_201_CREATED,
        )


class TrackingLocationHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, request_id):
        service_request = _get_authorized_request(request_id, request.user)
        locations = GpsLocation.objects.filter(
            service_request=service_request
        ).order_by("-recorded_at")
        serializer = GpsLocationSerializer(locations, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
