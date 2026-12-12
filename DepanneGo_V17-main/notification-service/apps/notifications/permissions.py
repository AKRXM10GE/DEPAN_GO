import secrets

from django.conf import settings
from rest_framework.permissions import BasePermission


class IsNotificationRecipient(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        return bool(
            user
            and getattr(user, "is_authenticated", False)
            and getattr(user, "is_active", True)
            and str(obj.recipient_id) == str(user.id)
        )


class HasInternalServiceSecret(BasePermission):
    def has_permission(self, request, view):
        expected = getattr(settings, "INTERNAL_SERVICE_SECRET", "")
        provided = request.headers.get("X-Internal-Secret", "")
        if not expected or not provided:
            return False
        return secrets.compare_digest(str(provided), str(expected))
