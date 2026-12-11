"""Root URL configuration for DepanneGo."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.common.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/drivers/", include("apps.drivers.urls")),
    path("api/v1/depanneurs/", include("apps.depanneurs.urls")),
    path("api/v1/mechanics/", include("apps.mechanics.urls")),
    path("api/v1/", include("apps.service_catalog.urls")),
    path("api/v1/admin/", include("apps.administration.urls")),
    path("api/v1/", include("apps.service_requests.urls")),
    path("api/v1/tracking/", include("apps.tracking.urls")),
    path("api/v1/messaging/", include("apps.messaging.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/reviews/", include("apps.reviews.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
