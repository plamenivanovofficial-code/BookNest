from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from kombu.exceptions import OperationalError

from .models import Review
from .tasks import recalculate_book_rating


@receiver([post_save, post_delete], sender=Review)
def refresh_book_rating(sender, instance, **kwargs):
    book_id = instance.book_id

    def schedule():
        try:
            recalculate_book_rating.delay(book_id)
        except OperationalError:
            # No broker, no problem: just count it right now.
            recalculate_book_rating.apply(args=(book_id,))

    transaction.on_commit(schedule)


@receiver(post_save, sender=Review)
def notify_book_owner_about_review(sender, instance, created, **kwargs):
    from apps.notifications.services import notify

    owner = instance.book.added_by
    if created and owner and owner.pk != instance.user_id:
        notify(
            owner,
            "Нов отзив за твоя книга",
            f"{instance.user.username} оцени „{instance.book}“ с {instance.rating}/5.",
            url=instance.book.get_absolute_url(),
            kind="community",
        )
