from django.urls import include, path

from apps.notifications.views import InternalNotificationStatsView, health_check

urlpatterns = [
    path("api/v1/health/", health_check, name="health-check"),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path(
        "internal/notifications/stats/",
        InternalNotificationStatsView.as_view(),
        name="internal-notification-stats",
    ),
]
