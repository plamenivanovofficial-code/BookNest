"""Sign up, login, profiles, settings and the personal dashboard."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, FormView, TemplateView, UpdateView

from apps.catalog.models import Book, ShelfItem
from apps.lending.models import LoanRequest

from .forms import AccountDeleteForm, AccountSettingsForm, LoginForm, ProfileForm, RegisterForm
from .models import Profile


class AnonymousOnlyMixin:
    """Already logged in? Then you have no business on the login page, off to the dashboard."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:dashboard")
        return super().dispatch(request, *args, **kwargs)


class RegisterView(AnonymousOnlyMixin, CreateView):
    """Creates the account, logs you in right away and drops you on the dashboard. No "check your inbox" drama."""

    form_class = RegisterForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("accounts:dashboard")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(self.request, f"Добре дошъл, {self.object.username}!")
        return response


class LoginView(AnonymousOnlyMixin, auth_views.LoginView):
    """Plain Django login, just wearing our form."""

    form_class = LoginForm
    template_name = "accounts/login.html"


class ProfileDetailView(DetailView):
    """Public profile. Private ones are only for the owner and the admins."""

    template_name = "accounts/profile_detail.html"
    context_object_name = "profile"

    def get_queryset(self):
        qs = Profile.objects.select_related("user")
        user = self.request.user
        if user.is_staff:
            return qs
        if user.is_authenticated:
            return qs.filter(Q(is_private=False) | Q(user=user))
        return qs.filter(is_private=False)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        owner = self.object.user
        context.update(
            added_books=owner.added_books.all()[:8],
            listings=owner.listings.select_related("book")[:8],
            reviews=owner.book_reviews.select_related("book")[:8],
            clubs=owner.reading_clubs.filter(is_private=False)[:8],
            read_count=owner.shelf_items.filter(status=ShelfItem.Status.READ).count(),
            is_own=self.request.user == owner,
        )
        return context


class ProfileUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    """You edit only your own profile. The object comes from request.user, not the URL, so playing with the id gets you nowhere."""

    form_class = ProfileForm
    template_name = "accounts/profile_form.html"
    success_message = "Профилът е обновен."

    def get_object(self, queryset=None):
        return self.request.user.profile

    def get_success_url(self):
        return self.object.get_absolute_url()


class AccountSettingsView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    """Names, favorite genres and the reading goal."""

    form_class = AccountSettingsForm
    template_name = "accounts/settings.html"
    success_url = reverse_lazy("accounts:dashboard")
    success_message = "Настройките са запазени."

    def get_object(self, queryset=None):
        return self.request.user


class AccountDeleteView(LoginRequiredMixin, FormView):
    """Deletes the account once you typed your name. We will miss you."""

    form_class = AccountDeleteForm
    template_name = "accounts/account_confirm_delete.html"
    success_url = reverse_lazy("home")

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "user": self.request.user}

    def form_valid(self, form):
        user = self.request.user
        logout(self.request)
        user.delete()
        messages.success(self.request, "Профилът ти е изтрит. Ще ни липсваш!")
        return super().form_valid(form)


class DashboardView(LoginRequiredMixin, TemplateView):
    """Your own home base: what you read, what you owe back and what to read next."""

    template_name = "accounts/dashboard.html"

    def get_context_data(self, **kwargs):
        from django.utils import timezone

        context = super().get_context_data(**kwargs)
        user = self.request.user
        read_this_year = user.shelf_items.filter(
            status=ShelfItem.Status.READ, finished_on__year=timezone.localdate().year
        ).count()
        favorite_ids = user.favorite_genres.values_list("pk", flat=True)
        recommendations = (
            Book.objects.filter(genres__in=favorite_ids).exclude(shelf_items__user=user).distinct()
            if favorite_ids
            else Book.objects.top_rated()
        )
        context.update(
            reading_now=user.shelf_items.filter(status=ShelfItem.Status.READING).select_related("book"),
            read_this_year=read_this_year,
            goal_percent=min(100, round(read_this_year * 100 / user.reading_goal)) if user.reading_goal else 0,
            pending_incoming=LoanRequest.objects.filter(listing__owner=user, status=LoanRequest.Status.PENDING).count(),
            active_borrowed=user.loan_requests.filter(status=LoanRequest.Status.APPROVED).select_related("listing__book"),
            recommendations=recommendations.prefetch_related("authors")[:4],
            recent_notifications=user.notifications.all()[:5],
        )
        return context
