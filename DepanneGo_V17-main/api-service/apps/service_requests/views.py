from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsDepanneur, IsDriver, IsMechanic

from .choices import RequestStatus, TERMINAL_STATUSES
from .models import ServiceRequest
from .permissions import IsRequestDriverOwner
from .serializers import (
    DiagnosticNoteSerializer,
    RequestStatusUpdateSerializer,
    ServiceRequestCreateSerializer,
    ServiceRequestSerializer,
)
from .services import (
    create_service_request,
    transition_request_status,
    update_diagnostic_note,
)


class DriverRequestListCreateView(APIView):
    permission_classes = [IsDriver]

    def get(self, request):
        queryset = ServiceRequest.objects.select_related(
            "driver", "depanneur__user", "mechanic__user"
        ).filter(driver=request.user)
        serializer = ServiceRequestSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = ServiceRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service_request = create_service_request(
            driver=request.user,
            **serializer.validated_data,
        )
        return Response(
            ServiceRequestSerializer(service_request).data,
            status=status.HTTP_201_CREATED,
        )


class DriverRequestHistoryView(generics.ListAPIView):
    permission_classes = [IsDriver]
    serializer_class = ServiceRequestSerializer

    def get_queryset(self):
        return ServiceRequest.objects.select_related(
            "driver", "depanneur__user", "mechanic__user"
        ).filter(
            driver=self.request.user,
            status__in=TERMINAL_STATUSES,
        )


class DriverRequestDetailView(APIView):
    permission_classes = [IsDriver, IsRequestDriverOwner]

    def get(self, request, id):
        service_request = get_object_or_404(
            ServiceRequest.objects.select_related(
                "driver", "depanneur__user", "mechanic__user"
            ),
            id=id,
        )
        self.check_object_permissions(request, service_request)
        return Response(
            ServiceRequestSerializer(service_request).data,
            status=status.HTTP_200_OK,
        )


class DriverRequestCancelView(APIView):
    permission_classes = [IsDriver]

    def post(self, request, id):
        get_object_or_404(ServiceRequest, id=id)
        service_request = transition_request_status(
            service_request_id=id,
            actor_user=request.user,
            new_status=RequestStatus.CANCELLED,
            note=request.data.get("note", "Cancelled by driver."),
        )
        return Response(
            ServiceRequestSerializer(service_request).data,
            status=status.HTTP_200_OK,
        )


class DepanneurRequestListView(generics.ListAPIView):
    permission_classes = [IsDepanneur]
    serializer_class = ServiceRequestSerializer

    def get_queryset(self):
        return ServiceRequest.objects.select_related(
            "driver", "depanneur__user", "mechanic__user"
        ).filter(
            depanneur__user=self.request.user,
        ).exclude(status__in=TERMINAL_STATUSES)


class DepanneurHistoryView(generics.ListAPIView):
    permission_classes = [IsDepanneur]
    serializer_class = ServiceRequestSerializer

    def get_queryset(self):
        return ServiceRequest.objects.select_related(
            "driver", "depanneur__user", "mechanic__user"
        ).filter(
            depanneur__user=self.request.user,
            status__in=TERMINAL_STATUSES,
        )


class DepanneurRequestStatusUpdateView(APIView):
    permission_classes = [IsDepanneur]

    def patch(self, request, id):
        get_object_or_404(ServiceRequest, id=id)
        serializer = RequestStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service_request = transition_request_status(
            service_request_id=id,
            actor_user=request.user,
            new_status=serializer.validated_data["status"],
            note=serializer.validated_data.get("note", ""),
        )
        return Response(
            ServiceRequestSerializer(service_request).data,
            status=status.HTTP_200_OK,
        )


class MechanicRequestListView(generics.ListAPIView):
    permission_classes = [IsMechanic]
    serializer_class = ServiceRequestSerializer

    def get_queryset(self):
        return ServiceRequest.objects.select_related(
            "driver", "depanneur__user", "mechanic__user"
        ).filter(
            mechanic__user=self.request.user,
        ).exclude(status__in=TERMINAL_STATUSES)


class MechanicHistoryView(generics.ListAPIView):
    permission_classes = [IsMechanic]
    serializer_class = ServiceRequestSerializer

    def get_queryset(self):
        return ServiceRequest.objects.select_related(
            "driver", "depanneur__user", "mechanic__user"
        ).filter(
            mechanic__user=self.request.user,
            status__in=TERMINAL_STATUSES,
        )


class MechanicRequestStatusUpdateView(APIView):
    permission_classes = [IsMechanic]

    def patch(self, request, id):
        get_object_or_404(ServiceRequest, id=id)
        serializer = RequestStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service_request = transition_request_status(
            service_request_id=id,
            actor_user=request.user,
            new_status=serializer.validated_data["status"],
            note=serializer.validated_data.get("note", ""),
        )
        return Response(
            ServiceRequestSerializer(service_request).data,
            status=status.HTTP_200_OK,
        )


class MechanicDiagnosticUpdateView(APIView):
    permission_classes = [IsMechanic]

    def patch(self, request, id):
        get_object_or_404(ServiceRequest, id=id)
        serializer = DiagnosticNoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service_request = update_diagnostic_note(
            service_request_id=id,
            actor_user=request.user,
            diagnostic_note=serializer.validated_data["diagnostic_note"],
        )
        return Response(
            ServiceRequestSerializer(service_request).data,
            status=status.HTTP_200_OK,
        )
