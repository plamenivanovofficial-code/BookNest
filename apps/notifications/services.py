from .models import Notification


def create_notification(recipient, title, message, url=""):
    """Create an in-app notification. Can later be called from async/background jobs."""
    return Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        url=url,
    )
