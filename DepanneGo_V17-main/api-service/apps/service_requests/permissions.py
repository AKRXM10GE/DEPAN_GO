from rest_framework.permissions import BasePermission


class IsRequestDriverOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        return bool(
            request.user
            and request.user.is_authenticated
            and obj.driver_id == request.user.id
        )


class IsAssignedDepanneur(BasePermission):
    def has_object_permission(self, request, view, obj):
        return bool(
            request.user
            and request.user.is_authenticated
            and obj.depanneur_id is not None
            and obj.depanneur.user_id == request.user.id
        )


class IsAssignedMechanic(BasePermission):
    def has_object_permission(self, request, view, obj):
        return bool(
            request.user
            and request.user.is_authenticated
            and obj.mechanic_id is not None
            and obj.mechanic.user_id == request.user.id
        )
