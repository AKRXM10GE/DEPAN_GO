from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Conversation, Message
from .permissions import IsConversationParticipant
from .serializers import (
    ConversationSerializer,
    MessageCreateSerializer,
    MessageSerializer,
)
from .services import (
    get_total_unread_messages_count,
    mark_conversation_messages_read,
    send_message,
)


class MessagePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class ConversationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        conversations = (
            Conversation.objects.select_related(
                "service_request", "driver", "provider"
            )
            .prefetch_related("messages")
            .filter(Q(driver=request.user) | Q(provider=request.user))
            .order_by("-updated_at")
        )
        serializer = ConversationSerializer(
            conversations, many=True, context={"request": request}
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class ConversationDetailView(APIView):
    permission_classes = [IsAuthenticated, IsConversationParticipant]

    def get(self, request, id):
        conversation = get_object_or_404(
            Conversation.objects.select_related(
                "service_request", "driver", "provider"
            ),
            id=id,
        )
        self.check_object_permissions(request, conversation)
        serializer = ConversationSerializer(
            conversation, context={"request": request}
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class ConversationMessagesView(APIView):
    permission_classes = [IsAuthenticated, IsConversationParticipant]

    def _get_conversation(self, request, id):
        conversation = get_object_or_404(
            Conversation.objects.select_related("driver", "provider"),
            id=id,
        )
        self.check_object_permissions(request, conversation)
        return conversation

    def get(self, request, id):
        conversation = self._get_conversation(request, id)
        messages = (
            Message.objects.select_related("sender")
            .filter(conversation=conversation)
            .order_by("created_at")
        )
        paginator = MessagePagination()
        page = paginator.paginate_queryset(messages, request, view=self)
        serializer = MessageSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request, id):
        conversation = self._get_conversation(request, id)
        serializer = MessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        message = send_message(
            conversation=conversation,
            sender=request.user,
            content=serializer.validated_data["content"],
        )
        return Response(
            MessageSerializer(message).data,
            status=status.HTTP_201_CREATED,
        )


class ConversationMarkReadView(APIView):
    permission_classes = [IsAuthenticated, IsConversationParticipant]

    def post(self, request, id):
        conversation = get_object_or_404(
            Conversation.objects.select_related("driver", "provider"),
            id=id,
        )
        self.check_object_permissions(request, conversation)
        marked_count = mark_conversation_messages_read(
            conversation=conversation,
            reader=request.user,
        )
        return Response(
            {"marked_read_count": marked_count},
            status=status.HTTP_200_OK,
        )


class UnreadMessageCountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {"unread_count": get_total_unread_messages_count(request.user)},
            status=status.HTTP_200_OK,
        )
