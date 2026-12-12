import os
import uuid

from django.db import connections
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .consumer import get_consumer_health_snapshot
from .models import Notification
from .permissions import HasInternalServiceSecret, IsNotificationRecipient
from .serializers import NotificationSerializer
from .services import (
    get_notification_stats,
    get_unread_notification_count,
    mark_all_notifications_read,
    mark_notification_read,
)


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
        db_ok = True
    except Exception:
        db_ok = False

    consumer_snapshot = get_consumer_health_snapshot() if db_ok else {"status": "unavailable", "connected": False}
    http_status = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return Response(
        {
            "status": "ok" if db_ok else "degraded",
            "service": "notification-service",
            "instance": os.getenv("INSTANCE_ID", "notification-1"),
            "database": "ok" if db_ok else "error",
            "consumer": consumer_snapshot,
            "version": "v1",
        },
        status=http_status,
    )


class NotificationPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        recipient_uuid = uuid.UUID(str(request.user.id))
        notifications = Notification.objects.filter(recipient_id=recipient_uuid)
        paginator = NotificationPagination()
        page = paginator.paginate_queryset(notifications, request, view=self)
        serializer = NotificationSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class UnreadNotificationCountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {"unread_count": get_unread_notification_count(request.user)},
            status=status.HTTP_200_OK,
        )


class NotificationMarkReadView(APIView):
    permission_classes = [IsAuthenticated, IsNotificationRecipient]

    def post(self, request, id):
        notification = get_object_or_404(Notification, id=id)
        self.check_object_permissions(request, notification)
        notification = mark_notification_read(
            notification=notification,
            user=request.user,
        )
        return Response(
            NotificationSerializer(notification).data,
            status=status.HTTP_200_OK,
        )


class NotificationMarkAllReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        updated_count = mark_all_notifications_read(user=request.user)
        return Response(
            {"marked_read_count": updated_count},
            status=status.HTTP_200_OK,
        )


class NotificationDeleteView(APIView):
    permission_classes = [IsAuthenticated, IsNotificationRecipient]

    def delete(self, request, id):
        notification = get_object_or_404(Notification, id=id)
        self.check_object_permissions(request, notification)
        notification.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class InternalNotificationStatsView(APIView):
    authentication_classes = []
    permission_classes = [HasInternalServiceSecret]

    def get(self, request):
        return Response(get_notification_stats(), status=status.HTTP_200_OK)
