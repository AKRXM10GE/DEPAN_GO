from django.urls import path

from .views import (
    ConversationDetailView,
    ConversationListView,
    ConversationMarkReadView,
    ConversationMessagesView,
    UnreadMessageCountView,
)

app_name = "messaging"

urlpatterns = [
    path("conversations/", ConversationListView.as_view(), name="conversation-list"),
    path(
        "conversations/<uuid:id>/",
        ConversationDetailView.as_view(),
        name="conversation-detail",
    ),
    path(
        "conversations/<uuid:id>/messages/",
        ConversationMessagesView.as_view(),
        name="conversation-messages",
    ),
    path(
        "conversations/<uuid:id>/read/",
        ConversationMarkReadView.as_view(),
        name="conversation-mark-read",
    ),
    path(
        "unread-count/",
        UnreadMessageCountView.as_view(),
        name="unread-message-count",
    ),
]
