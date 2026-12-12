import os

from django.db import connections
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.events.consumer import get_consumer_health_snapshot


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """Health-check endpoint verifying PostgreSQL and RabbitMQ consumer status."""
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
        db_ok = True
    except Exception:
        db_ok = False

    consumer_snapshot = (
        get_consumer_health_snapshot()
        if db_ok
        else {"status": "unavailable", "connected": False}
    )
    http_status = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return Response(
        {
            "status": "ok" if db_ok else "degraded",
            "service": "api-service",
            "instance": os.getenv("INSTANCE_ID", "api-1"),
            "database": "ok" if db_ok else "error",
            "consumer": consumer_snapshot,
            "message": "DepanneGo API is running",
            "version": "v1",
        },
        status=http_status,
    )
