from rest_framework import permissions


class IsOwnerOrModeratorOrReadOnly(permissions.BasePermission):
    """Everyone can look. Only the owner or a moderator can touch."""

    message = "Можеш да променяш само собственото си съдържание."

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.can_be_managed_by(request.user)
