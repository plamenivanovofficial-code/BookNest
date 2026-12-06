from django.apps import AppConfig


class CommunityConfig(AppConfig):
    """The community part: reading clubs, topics and comments."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.community"

    def ready(self):
        from . import signals  # noqa: F401
