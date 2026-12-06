"""Notification views."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import ListView

from .models import Notification


class NotificationListView(LoginRequiredMixin, ListView):
    """My notifications. ?unread=1 for just the new ones."""

    template_name = "notifications/notification_list.html"
    context_object_name = "notifications"
    paginate_by = 20

    def get_queryset(self):
        qs = Notification.objects.filter(recipient=self.request.user)
        if self.request.GET.get("unread"):
            qs = qs.unread()
        return qs


class MarkNotificationReadView(LoginRequiredMixin, View):
    """Marks as read and follows the link, but only if it points back to our own site."""

    def post(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
        notification.mark_read()
        # Only follow links back into our own site, no surprise trips elsewhere.
        if notification.url and url_has_allowed_host_and_scheme(notification.url, allowed_hosts={request.get_host()}):
            return redirect(notification.url)
        return redirect("notifications:list")


class MarkAllReadView(LoginRequiredMixin, View):
    """Everything read in one click. Inbox zero, basically."""

    def post(self, request):
        updated = Notification.objects.filter(recipient=request.user).unread().update(is_read=True)
        messages.success(request, f"Маркирани като прочетени: {updated}.")
        return redirect("notifications:list")
