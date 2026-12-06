from django.apps import AppConfig
from django.db.models.signals import post_migrate


def _sync_groups(sender, **kwargs):
    """Waits for the very last app to migrate, otherwise half the permissions don't exist yet."""
    from django.apps import apps

    migrated = [cfg for cfg in apps.get_app_configs() if cfg.models_module is not None]
    if sender is not migrated[-1]:
        return
    from .roles import sync_groups

    sync_groups()


class AccountsConfig(AppConfig):
    """Hooks up the signals and fixes the role groups after every migrate, all by itself."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    verbose_name = "Потребители"

    def ready(self):
        from . import signals  # noqa: F401  (registers signal handlers)

        post_migrate.connect(_sync_groups, dispatch_uid="accounts_sync_groups")
