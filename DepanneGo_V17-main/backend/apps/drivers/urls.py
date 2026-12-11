from django.urls import path

from .views import DriverMeView

app_name = "drivers"

urlpatterns = [
    path("me/", DriverMeView.as_view(), name="driver-me"),
]
