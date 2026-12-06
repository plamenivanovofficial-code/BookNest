def unread_notifications(request):
    """Unread count for the bell badge, available in every template."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {"unread_notifications_count": 0}
    return {"unread_notifications_count": user.notifications.filter(is_read=False).count()}
