from django.apps import AppConfig


class ApiConfig(AppConfig):
    """The REST API. Owns no models, just shows everybody else's as JSON."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.api"
