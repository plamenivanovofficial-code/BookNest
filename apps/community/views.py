from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import ListView, DetailView, CreateView
from .models import ReadingClub, Discussion
from .forms import ReadingClubForm, DiscussionForm


class ReadingClubListView(ListView):
    model = ReadingClub
    template_name = "community/club_list.html"
    context_object_name = "clubs"

    def get_queryset(self):
        qs = ReadingClub.objects.filter(is_private=False)
        if self.request.user.is_authenticated:
            from django.db.models import Q
            qs = ReadingClub.objects.filter(Q(is_private=False) | Q(members=self.request.user) | Q(created_by=self.request.user)).distinct()
        return qs


class ReadingClubDetailView(DetailView):
    model = ReadingClub
    template_name = "community/club_detail.html"
    context_object_name = "club"

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_authenticated:
            from django.db.models import Q
            return qs.filter(Q(is_private=False) | Q(members=self.request.user) | Q(created_by=self.request.user))
        return qs.filter(is_private=False)


class ReadingClubCreateView(LoginRequiredMixin, CreateView):
    model = ReadingClub
    form_class = ReadingClubForm
    template_name = "community/club_form.html"

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        self.object.members.add(self.request.user)
        return response

    def get_success_url(self):
        return reverse("community:club_detail", kwargs={"pk": self.object.pk})


class ClubMembershipView(LoginRequiredMixin, View):
    def post(self, request, pk):
        club = get_object_or_404(ReadingClub, pk=pk)
        if club.is_private and not club.members.filter(pk=request.user.pk).exists() and club.created_by_id != request.user.id:
            messages.error(request, "Този клуб е частен.")
        elif club.members.filter(pk=request.user.pk).exists():
            club.members.remove(request.user)
            messages.success(request, "Напусна клуба.")
        else:
            club.members.add(request.user)
            messages.success(request, "Стана член на клуба.")
        return redirect("community:club_detail", pk=pk)


class DiscussionListView(ListView):
    model = Discussion
    template_name = "community/discussion_list.html"
    context_object_name = "discussions"

    def get_queryset(self):
        return Discussion.objects.filter(club_id=self.kwargs["club_pk"], club__is_private=False).select_related("author", "club")


class DiscussionCreateView(LoginRequiredMixin, CreateView):
    model = Discussion
    form_class = DiscussionForm
    template_name = "community/discussion_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.club = get_object_or_404(ReadingClub, pk=kwargs["club_pk"])
        if self.club.is_private and not self.club.members.filter(pk=request.user.pk).exists():
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.club = self.club
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("community:club_detail", kwargs={"pk": self.club.pk})
