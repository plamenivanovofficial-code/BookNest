from django.core import mail
from django.test import TestCase
from django.urls import reverse

from apps.core.testing import make_user
from apps.notifications.models import Notification
from apps.notifications.services import notify


class NotificationTests(TestCase):
    def test_notify_creates_notification_and_sends_email(self):
        user = make_user()
        mail.outbox.clear()
        with self.captureOnCommitCallbacks(execute=True):
            notify(user, "Заглавие", "Текст", url="/catalog/")
        self.assertTrue(user.notifications.filter(title="Заглавие", emailed=True).exists())
        self.assertEqual(len(mail.outbox), 1)

    def test_mark_read_ignores_external_urls(self):
        user = make_user()
        n = Notification.objects.create(recipient=user, title="t", message="m", url="https://evil.example.com/")
        self.client.force_login(user)
        response = self.client.post(reverse("notifications:mark_read", args=[n.pk]))
        self.assertRedirects(response, reverse("notifications:list"))
        n.refresh_from_db()
        self.assertTrue(n.is_read)

    def test_user_cannot_read_others_notifications(self):
        n = Notification.objects.create(recipient=make_user("a"), title="t", message="m")
        self.client.force_login(make_user("b"))
        self.assertEqual(self.client.post(reverse("notifications:mark_read", args=[n.pk])).status_code, 404)
