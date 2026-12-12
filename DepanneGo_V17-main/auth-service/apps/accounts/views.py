import os

from django.db import connections
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView

from apps.events.consumer import get_consumer_health_snapshot

from .keys import get_jwks_payload
from .serializers import (
    DepanneGoTokenRefreshSerializer,
    LoginSerializer,
    LogoutSerializer,
    RegisterSerializer,
    UserProfileUpdateSerializer,
    UserPublicSerializer,
)
from .tokens import issue_tokens_for_user


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
        db_ok = True
    except Exception:
        db_ok = False

    consumer_snapshot = get_consumer_health_snapshot() if db_ok else {"status": "unavailable", "connected": False}
    http_status = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return Response(
        {
            "status": "ok" if db_ok else "degraded",
            "service": "auth-service",
            "instance": os.getenv("INSTANCE_ID", "auth-1"),
            "database": "ok" if db_ok else "error",
            "consumer": consumer_snapshot,
            "version": "v1",
        },
        status=http_status,
    )


class JwksView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(get_jwks_payload(), status=status.HTTP_200_OK)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        tokens = issue_tokens_for_user(user)
        user_data = UserPublicSerializer(user, context={"request": request}).data

        return Response(
            {
                "access": tokens["access"],
                "refresh": tokens["refresh"],
                "user": user_data,
            },
            status=status.HTTP_201_CREATED,
        )


class DepanneGoTokenRefreshView(TokenRefreshView):
    serializer_class = DepanneGoTokenRefreshSerializer


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {"detail": "Successfully logged out."},
            status=status.HTTP_200_OK,
        )


class MeView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        serializer = UserPublicSerializer(
            request.user,
            context={"request": request},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request):
        serializer = UserProfileUpdateSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserPublicSerializer(user, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )
