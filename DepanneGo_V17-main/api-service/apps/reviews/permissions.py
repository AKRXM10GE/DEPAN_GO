from rest_framework.permissions import BasePermission


class IsReviewOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and obj.driver_id == user.id
        )
