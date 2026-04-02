from rest_framework.permissions import BasePermission

from finance.models import User


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.ADMIN
        )


class IsAnalystOrAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in {User.Role.ANALYST, User.Role.ADMIN}
        )


class IsDashboardViewer(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)
