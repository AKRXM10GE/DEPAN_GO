from django.urls import path

from .views import (
    ProviderServiceListView,
    ServiceItemDetailView,
    ServiceItemListView,
)

app_name = "service_catalog"

urlpatterns = [
    path("services/", ServiceItemListView.as_view(), name="service-list"),
    path("services/<uuid:id>/", ServiceItemDetailView.as_view(), name="service-detail"),
    path(
        "providers/<uuid:provider_id>/services/",
        ProviderServiceListView.as_view(),
        name="provider-service-list",
    ),
]
