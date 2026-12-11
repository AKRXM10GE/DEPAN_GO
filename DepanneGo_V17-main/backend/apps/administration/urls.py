from django.urls import path

from .views import (
    ApproveProfessionalView,
    PendingProfessionalsListView,
    RejectProfessionalView,
    SuspendProfessionalView,
)

app_name = "administration"

urlpatterns = [
    path(
        "professionals/pending/",
        PendingProfessionalsListView.as_view(),
        name="pending-professionals",
    ),
    path(
        "professionals/<uuid:id>/approve/",
        ApproveProfessionalView.as_view(),
        name="approve-professional",
    ),
    path(
        "professionals/<uuid:id>/reject/",
        RejectProfessionalView.as_view(),
        name="reject-professional",
    ),
    path(
        "professionals/<uuid:id>/suspend/",
        SuspendProfessionalView.as_view(),
        name="suspend-professional",
    ),
]
