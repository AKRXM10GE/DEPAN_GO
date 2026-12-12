from django.urls import path

from .views import (
    TrackingDetailView,
    TrackingLocationHistoryView,
    TrackingLocationView,
)

app_name = "tracking"

urlpatterns = [
    path("<uuid:request_id>/", TrackingDetailView.as_view(), name="tracking-detail"),
    path(
        "<uuid:request_id>/location/",
        TrackingLocationView.as_view(),
        name="tracking-location-create",
    ),
    path(
        "<uuid:request_id>/locations/",
        TrackingLocationHistoryView.as_view(),
        name="tracking-location-history",
    ),
]
