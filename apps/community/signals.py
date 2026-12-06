from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.notifications.services import notify

from .models import Comment


@receiver(post_save, sender=Comment)
def notify_discussion_author(sender, instance, created, **kwargs):
    discussion = instance.discussion
    if created and discussion.author_id != instance.author_id:
        notify(
            discussion.author,
            "Нов коментар",
            f"{instance.author.username} коментира темата „{discussion.title}“.",
            url=discussion.get_absolute_url(),
            kind="community",
        )
