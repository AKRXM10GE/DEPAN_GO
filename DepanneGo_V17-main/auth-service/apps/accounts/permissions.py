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


class IsAdmin(HasRolePermission):
    allowed_roles = (User.Role.ADMIN,)
