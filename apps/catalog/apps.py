from django.apps import AppConfig


class CatalogConfig(AppConfig):
    """The catalog: books, authors, genres, reviews and personal shelves."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.catalog"

    def ready(self):
        from . import signals  # noqa: F401
