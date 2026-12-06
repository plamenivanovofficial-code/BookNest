from django.core.management.base import BaseCommand

from apps.accounts.roles import ROLE_PERMISSIONS, sync_groups


class Command(BaseCommand):
    """Rebuilds the groups by hand, for when someone deleted them in the admin "by accident"."""

    help = "Creates the Readers and Librarians groups with their permissions."

    def handle(self, *args, **options):
        sync_groups()
        for name, perms in ROLE_PERMISSIONS.items():
            self.stdout.write(self.style.SUCCESS(f"{name}: {len(perms)} permissions"))
