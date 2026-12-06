"""Definition of the user groups and the permissions each one receives.

The groups are created (or refreshed) automatically after every ``migrate``
and can also be rebuilt with ``python manage.py setup_groups``.
"""

from django.contrib.auth.models import Group, Permission

READERS_GROUP = "Readers"
LIBRARIANS_GROUP = "Librarians"

ROLE_PERMISSIONS = {
    # Regular readers: they can add stuff, but hands off other people's content.
    READERS_GROUP: [
        "catalog.add_book",
        "catalog.add_review",
        "catalog.view_book",
        "lending.add_listing",
        "lending.add_loanrequest",
        "community.add_readingclub",
        "community.add_discussion",
    ],
    # Librarians: they keep the catalog tidy and moderate everyone's posts.
    LIBRARIANS_GROUP: [
        "catalog.add_book",
        "catalog.change_book",
        "catalog.delete_book",
        "catalog.add_author",
        "catalog.change_author",
        "catalog.add_genre",
        "catalog.change_genre",
        "catalog.change_review",
        "catalog.delete_review",
        "lending.view_listing",
        "lending.change_listing",
        "lending.view_loanrequest",
        "community.change_readingclub",
        "community.change_discussion",
        "community.delete_discussion",
        "notifications.add_notification",
        "notifications.view_notification",
    ],
}


def sync_groups():
    """Creates the groups and hands out permissions. Run it as often as you like, nothing breaks."""
    for group_name, perm_codes in ROLE_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        perms = []
        for code in perm_codes:
            app_label, codename = code.split(".")
            perm = Permission.objects.filter(content_type__app_label=app_label, codename=codename).first()
            if perm:
                perms.append(perm)
        group.permissions.set(perms)
