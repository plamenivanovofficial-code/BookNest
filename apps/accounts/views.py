from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views.generic import CreateView, DetailView, UpdateView
from django.urls import reverse
from .forms import RegisterForm, ProfileForm
from .models import Profile


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = "accounts/register.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        return response

    def get_success_url(self):
        return reverse("accounts:profile", kwargs={"pk": self.request.user.profile.pk})


class ProfileDetailView(DetailView):
    model = Profile
    template_name = "accounts/profile_detail.html"
    context_object_name = "profile"

    def get_queryset(self):
        qs = super().get_queryset().select_related("user")
        if self.request.user.is_staff:
            return qs
        return qs.filter(is_private=False) | qs.filter(user=self.request.user)


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = Profile
    form_class = ProfileForm
    template_name = "accounts/profile_form.html"

    def get_queryset(self):
        return Profile.objects.filter(user=self.request.user)

    def get_success_url(self):
        return reverse("accounts:profile", kwargs={"pk": self.object.pk})
