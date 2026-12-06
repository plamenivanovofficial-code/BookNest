from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """All notifications and whether an email was sent."""

    list_display = ("title", "recipient", "kind", "is_read", "emailed", "created_at")
    list_filter = ("kind", "is_read", "created_at")
    search_fields = ("title", "message", "recipient__username")
