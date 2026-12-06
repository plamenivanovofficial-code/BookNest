"""The one door other apps use to notify people. The real work (saving and emailing) happens in a Celery worker, and the task only starts after the database transaction commits, so the worker never sees half-saved data."""

from django.db import transaction


def notify(recipient, title, message, url="", kind="system"):
    from .tasks import create_and_send_notification

    payload = {"recipient_id": recipient.pk, "title": title, "message": message, "url": url, "kind": kind}
    transaction.on_commit(lambda: create_and_send_notification.delay(**payload))
