from rest_framework.permissions import BasePermission

from .models import User


class HasRolePermission(BasePermission):
    allowed_roles = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role in self.allowed_roles
        )


class IsDriver(HasRolePermission):
    allowed_roles = (User.Role.DRIVER,)


class IsDepanneur(HasRolePermission):
    allowed_roles = (User.Role.DEPANNEUR,)


class IsMechanic(HasRolePermission):
    allowed_roles = (User.Role.MECHANIC,)


class IsAdmin(HasRolePermission):
    allowed_roles = (User.Role.ADMIN,)


class IsOwnerOrAdmin(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        if user.role == User.Role.ADMIN or user.is_staff:
            return True
        if obj == user:
            return True
        owner = getattr(obj, "user", None)
        return owner == user
