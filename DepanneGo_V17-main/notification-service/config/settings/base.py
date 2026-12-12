"""Base Django settings for notification-service."""
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

from apps.auth_jwt.keys import get_jwt_public_key

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


def get_env_required(var_name: str, context: str = "") -> str:
    value = os.getenv(var_name)
    if not value:
        detail = f" ({context})" if context else ""
        raise ImproperlyConfigured(
            f"Missing required environment variable '{var_name}'{detail}."
        )
    return value


SECRET_KEY = get_env_required("SECRET_KEY", "Django signing key")

ALLOWED_HOSTS = [
    h.strip()
    for h in os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if h.strip()
]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "apps.notifications",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DB_NAME = get_env_required("DB_NAME", "PostgreSQL database name")
DB_USER = get_env_required("DB_USER", "PostgreSQL username")
DB_PASSWORD = get_env_required("DB_PASSWORD", "PostgreSQL password")
DB_HOST = get_env_required("DB_HOST", "PostgreSQL host")
DB_PORT = get_env_required("DB_PORT", "PostgreSQL port")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": DB_NAME,
        "USER": DB_USER,
        "PASSWORD": DB_PASSWORD,
        "HOST": DB_HOST,
        "PORT": DB_PORT,
    }
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Algiers"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Validate RS256 public key availability on startup (required in prod)
JWT_PUBLIC_KEY_PEM = get_jwt_public_key()
JWT_ISSUER = os.getenv("JWT_ISSUER", "depannego-auth")
JWT_AUDIENCE = os.getenv("JWT_AUDIENCE", "depannego-api")

SIMPLE_JWT = {
    "ISSUER": JWT_ISSUER,
    "AUDIENCE": JWT_AUDIENCE,
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "apps.auth_jwt.stateless.StatelessJWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
    ),
    "UNAUTHENTICATED_USER": None,
}

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
CORS_ALLOW_CREDENTIALS = True

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/%2F")
RABBITMQ_EXCHANGE = os.getenv("RABBITMQ_EXCHANGE", "depannego.events")
RABBITMQ_DLX_EXCHANGE = os.getenv("RABBITMQ_DLX_EXCHANGE", "depannego.dlx")
RABBITMQ_DLQ_QUEUE = os.getenv("RABBITMQ_DLQ_QUEUE", "depannego.dlq")
RABBITMQ_NOTIFICATION_QUEUE = os.getenv(
    "RABBITMQ_NOTIFICATION_QUEUE", "depannego.notifications"
)
RABBITMQ_MAX_RETRIES = int(os.getenv("RABBITMQ_MAX_RETRIES", "3"))
RABBITMQ_SOCKET_TIMEOUT = int(os.getenv("RABBITMQ_SOCKET_TIMEOUT", "3"))

INTERNAL_SERVICE_SECRET = os.getenv(
    "INTERNAL_SERVICE_SECRET", "dev-internal-secret"
)
