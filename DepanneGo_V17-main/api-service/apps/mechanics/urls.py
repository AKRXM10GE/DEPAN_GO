from django.urls import path

from .views import (
    MechanicMeView,
    MechanicPublicDetailView,
    MechanicPublicListView,
)

app_name = "mechanics"

urlpatterns = [
    path("me/", MechanicMeView.as_view(), name="mechanic-me"),
    path("", MechanicPublicListView.as_view(), name="mechanic-list"),
    path("<uuid:id>/", MechanicPublicDetailView.as_view(), name="mechanic-detail"),
]
