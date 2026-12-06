from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class OwnerOrModeratorRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Lets in the owner or someone allowed to change the model (a librarian). Everyone else gets a 403."""

    def test_func(self):
        return self.get_object().can_be_managed_by(self.request.user)

    def get_object(self, queryset=None):
        # Cache it, so the permission check and the view don't both hit the database.
        if not hasattr(self, "_cached_object"):
            self._cached_object = super().get_object(queryset)
        return self._cached_object


class SuccessMessageOnDeleteMixin:
    """A flash message after delete, because DeleteView doesn't think of it by itself."""

    success_message = ""

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.success_message:
            messages.success(self.request, self.success_message)
        return response


class PageTitleMixin:
    """Hands ``page_title`` to the template so list pages can share one layout."""

    page_title = ""

    def get_page_title(self):
        return self.page_title

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = self.get_page_title()
        return context
