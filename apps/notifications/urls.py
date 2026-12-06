from django.urls import path

from .views import MarkAllReadView, MarkNotificationReadView, NotificationListView

app_name = "notifications"

urlpatterns = [
    path("", NotificationListView.as_view(), name="list"),
    path("read-all/", MarkAllReadView.as_view(), name="mark_all_read"),
    path("<int:pk>/read/", MarkNotificationReadView.as_view(), name="mark_read"),
]
