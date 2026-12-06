from django.apps import AppConfig


class LendingConfig(AppConfig):
    """Lending: listings for real paper books and requests for them."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.lending"

    def ready(self):
        from . import signals  # noqa: F401
