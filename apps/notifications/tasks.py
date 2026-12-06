import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.utils import timezone

from .models import Notification

logger = logging.getLogger(__name__)


@shared_task(bind=True, autoretry_for=(ConnectionError,), retry_backoff=True, max_retries=3)
def create_and_send_notification(self, recipient_id, title, message, url="", kind="system"):
    """Saves the notification on the site and sends the same thing by email."""
    user = get_user_model().objects.filter(pk=recipient_id).first()
    if user is None:
        logger.warning("Notification skipped: user %s no longer exists", recipient_id)
        return None
    notification = Notification.objects.create(recipient=user, title=title, message=message, url=url, kind=kind)
    if user.email:
        link = f"{settings.SITE_URL}{url}" if url else settings.SITE_URL
        send_mail(
            subject=f"BookNest: {title}",
            message=f"{message}\n\n{link}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
        notification.emailed = True
        notification.save(update_fields=["emailed"])
    return notification.pk


@shared_task
def send_due_date_reminders(days_before=2):
    """Daily job: pokes borrowers whose book is due soon (or already late)."""
    from apps.lending.models import LoanRequest

    limit = timezone.localdate() + timedelta(days=days_before)
    loans = LoanRequest.objects.filter(
        status=LoanRequest.Status.APPROVED, due_date__lte=limit, reminder_sent=False
    ).select_related("listing__book", "requester")
    count = 0
    for loan in loans:
        overdue = loan.due_date < timezone.localdate()
        create_and_send_notification.delay(
            recipient_id=loan.requester_id,
            title="Книгата е просрочена" if overdue else "Наближава срокът за връщане",
            message=f"„{loan.listing.book}“ трябва да бъде върната до {loan.due_date:%d.%m.%Y}.",
            url="/lending/my-requests/",
            kind=Notification.Kind.REMINDER,
        )
        loan.reminder_sent = True
        loan.save(update_fields=["reminder_sent"])
        count += 1
    logger.info("Sent %s due date reminders", count)
    return count


@shared_task
def purge_old_notifications(days=60):
    """Weekly job: throws away read notifications older than ``days``. Spring cleaning."""
    cutoff = timezone.now() - timedelta(days=days)
    deleted, _ = Notification.objects.filter(is_read=True, created_at__lt=cutoff).delete()
    return deleted
