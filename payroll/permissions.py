from rest_framework import permissions


class IsCEO(permissions.BasePermission):
    def has_permission(self, request, view):
        return getattr(request.user, "role", None) == "CEO"


class IsManager(permissions.BasePermission):
    def has_permission(self, request, view):
        return getattr(request.user, "role", None) == "MANAGER"


class IsCEOOrManager(permissions.BasePermission):
    def has_permission(self, request, view):
        return getattr(request.user, "role", None) in {"CEO", "MANAGER"}
