from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    """Notifications on the site and by email. Celery does the heavy lifting."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.notifications"
