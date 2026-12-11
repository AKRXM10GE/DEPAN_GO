from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification
from .permissions import IsNotificationRecipient
from .serializers import NotificationSerializer
from .services import (
    get_unread_notification_count,
    mark_all_notifications_read,
    mark_notification_read,
)


class NotificationPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifications = Notification.objects.select_related(
            "service_request", "related_message"
        ).filter(recipient=request.user)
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
