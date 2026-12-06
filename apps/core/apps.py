from django.apps import AppConfig


class CoreConfig(AppConfig):
    """The shared toolbox: abstract models, mixins, validators and template tags."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    verbose_name = "Core"
