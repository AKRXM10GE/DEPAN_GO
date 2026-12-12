from django.urls import path

from .views import (
    DriverMyReviewsView,
    ProviderReviewsListView,
    ReviewCreateView,
    ReviewDetailView,
)

app_name = "reviews"

urlpatterns = [
    path("", ReviewCreateView.as_view(), name="review-create"),
    path("me/", DriverMyReviewsView.as_view(), name="driver-review-list"),
    path(
        "providers/<uuid:provider_id>/",
        ProviderReviewsListView.as_view(),
        name="provider-review-list",
    ),
    path("<uuid:id>/", ReviewDetailView.as_view(), name="review-detail"),
]
