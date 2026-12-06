from django.db import models


class TimeStampedModel(models.Model):
    """Abstract model: remembers when something was created and last touched."""

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Създадено на")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Обновено на")

    class Meta:
        abstract = True


class OwnedModel(models.Model):
    """Abstract model for things that belong to someone. Subclasses say which field is the owner in ``owner_field`` and the permission check works the same for all of them."""

    owner_field = "owner"

    class Meta:
        abstract = True

    def get_owner(self):
        return getattr(self, self.owner_field)

    def is_owned_by(self, user):
        return bool(user and user.is_authenticated and getattr(self, f"{self.owner_field}_id") == user.pk)

    def can_be_managed_by(self, user):
        """Owners can always manage their stuff. Moderators need the change permission for the model."""
        if self.is_owned_by(user):
            return True
        opts = self._meta
        return bool(user and user.is_authenticated and user.has_perm(f"{opts.app_label}.change_{opts.model_name}"))
