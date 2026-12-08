"""The one door other apps use to notify people. The real work (saving and emailing) happens in a Celery worker, and the task only starts after the database transaction commits, so the worker never sees half-saved data."""

import logging

from django.db import transaction
from kombu.exceptions import OperationalError

logger = logging.getLogger(__name__)


def notify(recipient, title, message, url="", kind="system"):
    from .tasks import create_and_send_notification

    payload = {"recipient_id": recipient.pk, "title": title, "message": message, "url": url, "kind": kind}

    def send():
        try:
            create_and_send_notification.delay(**payload)
        except OperationalError:
            # Redis is down or misconfigured? No drama, do it right here instead of losing the notification.
            logger.warning("Celery broker unavailable, sending notification synchronously")
            create_and_send_notification.apply(kwargs=payload)

    transaction.on_commit(send)
