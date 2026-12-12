from django.urls import path

from .views import (
    DepanneurHistoryView,
    DepanneurRequestListView,
    DepanneurRequestStatusUpdateView,
    DriverRequestCancelView,
    DriverRequestDetailView,
    DriverRequestHistoryView,
    DriverRequestListCreateView,
    MechanicDiagnosticUpdateView,
    MechanicHistoryView,
    MechanicRequestListView,
    MechanicRequestStatusUpdateView,
)

app_name = "service_requests"

urlpatterns = [
    path(
        "driver/requests/",
        DriverRequestListCreateView.as_view(),
        name="driver-request-list-create",
    ),
    path(
        "driver/requests/history/",
        DriverRequestHistoryView.as_view(),
        name="driver-request-history",
    ),
    path(
        "driver/requests/<uuid:id>/",
        DriverRequestDetailView.as_view(),
        name="driver-request-detail",
    ),
    path(
        "driver/requests/<uuid:id>/cancel/",
        DriverRequestCancelView.as_view(),
        name="driver-request-cancel",
    ),
    path(
        "depanneur/requests/",
        DepanneurRequestListView.as_view(),
        name="depanneur-request-list",
    ),
    path(
        "depanneur/requests/<uuid:id>/status/",
        DepanneurRequestStatusUpdateView.as_view(),
        name="depanneur-request-status",
    ),
    path(
        "depanneur/history/",
        DepanneurHistoryView.as_view(),
        name="depanneur-history",
    ),
    path(
        "mechanic/requests/",
        MechanicRequestListView.as_view(),
        name="mechanic-request-list",
    ),
    path(
        "mechanic/requests/<uuid:id>/status/",
        MechanicRequestStatusUpdateView.as_view(),
        name="mechanic-request-status",
    ),
    path(
        "mechanic/requests/<uuid:id>/diagnostic/",
        MechanicDiagnosticUpdateView.as_view(),
        name="mechanic-request-diagnostic",
    ),
    path(
        "mechanic/history/",
        MechanicHistoryView.as_view(),
        name="mechanic-history",
    ),
]
