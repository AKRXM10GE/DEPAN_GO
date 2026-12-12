from django.urls import path

from .views import (
    DepanneurMeView,
    DepanneurPublicDetailView,
    DepanneurPublicListView,
)

app_name = "depanneurs"

urlpatterns = [
    path("me/", DepanneurMeView.as_view(), name="depanneur-me"),
    path("", DepanneurPublicListView.as_view(), name="depanneur-list"),
    path("<uuid:id>/", DepanneurPublicDetailView.as_view(), name="depanneur-detail"),
]
