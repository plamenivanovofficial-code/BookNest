"""On-site notifications."""

from django.conf import settings
from django.db import models


class NotificationQuerySet(models.QuerySet):
    """Handy queries for notifications."""

    def unread(self):
        return self.filter(is_read=False)


class Notification(models.Model):
    """A message for one user. Shows up under the bell and optionally by email."""

    class Kind(models.TextChoices):
        """What kind of notification, for the label in the list."""

        LOAN = "loan", "Заемане"
        COMMUNITY = "community", "Общност"
        REMINDER = "reminder", "Напомняне"
        SYSTEM = "system", "Система"

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.SYSTEM)
    title = models.CharField(max_length=160)
    message = models.TextField(max_length=1000)
    url = models.CharField(max_length=300, blank=True)
    is_read = models.BooleanField(default=False)
    emailed = models.BooleanField(default=False, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = NotificationQuerySet.as_manager()

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "известие"
        verbose_name_plural = "известия"
        indexes = [models.Index(fields=("recipient", "is_read"), name="notif_recipient_unread_idx")]

    def __str__(self):
        return f"{self.title} → {self.recipient}"

    def mark_read(self):
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=["is_read"])
