"""Views for clubs, topics and comments."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from django.views.generic.edit import FormMixin

from apps.core.mixins import OwnerOrModeratorRequiredMixin, SuccessMessageOnDeleteMixin

from .forms import CommentForm, DiscussionForm, ReadingClubForm
from .models import Discussion, ReadingClub


def visible_clubs(user):
    qs = ReadingClub.objects.all()
    if not user.is_authenticated:
        return qs.filter(is_private=False)
    if user.is_staff:
        return qs
    return qs.filter(Q(is_private=False) | Q(members=user) | Q(created_by=user)).distinct()


class ReadingClubListView(ListView):
    """Clubs you are allowed to see. Add ?mine=1 for just yours."""

    template_name = "community/club_list.html"
    context_object_name = "clubs"
    paginate_by = 12

    def get_queryset(self):
        qs = visible_clubs(self.request.user).annotate(member_total=Count("members", distinct=True))
        if self.request.GET.get("mine") and self.request.user.is_authenticated:
            qs = qs.filter(members=self.request.user)
        return qs.select_related("current_book").order_by("name")


class ReadingClubDetailView(DetailView):
    """The club page: members and latest topics."""

    template_name = "community/club_detail.html"
    context_object_name = "club"

    def get_queryset(self):
        return visible_clubs(self.request.user).select_related("created_by", "current_book")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        club, user = self.object, self.request.user
        context["members"] = club.members.select_related("profile")
        context["discussions"] = club.discussions.select_related("author").annotate(comment_total=Count("comments")).order_by("-is_pinned", "-created_at")[:5]
        context["is_member"] = club.has_member(user)
        context["can_manage"] = user.is_authenticated and club.can_be_managed_by(user)
        return context


class ReadingClubCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    """New club. The founder joins automatically, obviously."""

    model = ReadingClub
    form_class = ReadingClubForm
    template_name = "community/club_form.html"
    success_message = "Клубът „%(name)s“ е създаден."

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        self.object.members.add(self.request.user)
        return response


class ReadingClubUpdateView(OwnerOrModeratorRequiredMixin, SuccessMessageMixin, UpdateView):
    """Edit a club: the founder or a librarian."""

    model = ReadingClub
    form_class = ReadingClubForm
    template_name = "community/club_form.html"
    success_message = "Клубът е обновен."


class ReadingClubDeleteView(OwnerOrModeratorRequiredMixin, SuccessMessageOnDeleteMixin, DeleteView):
    """Delete a club after confirming. Founder only, not even a librarian."""

    model = ReadingClub
    template_name = "community/club_confirm_delete.html"
    success_url = reverse_lazy("community:club_list")
    success_message = "Клубът е изтрит."

    def test_func(self):
        # Only the founder can nuke the whole club.
        return self.get_object().is_owned_by(self.request.user)


class ClubMembershipView(LoginRequiredMixin, View):
    """Join or leave a club. POST only."""

    def post(self, request, pk):
        club = get_object_or_404(ReadingClub, pk=pk)
        if club.created_by_id == request.user.id:
            messages.error(request, "Основателят не може да напусне клуба си.")
        elif club.members.filter(pk=request.user.pk).exists():
            club.members.remove(request.user)
            messages.success(request, "Напусна клуба.")
        elif club.is_private:
            messages.error(request, "Този клуб е частен.")
        else:
            club.members.add(request.user)
            messages.success(request, f"Добре дошъл в „{club.name}“!")
        return redirect(club)


class ClubMemberRequiredMixin(LoginRequiredMixin):
    """Grabs the club from the URL and lets in members only."""

    def dispatch(self, request, *args, **kwargs):
        self.club = get_object_or_404(ReadingClub, pk=kwargs["club_pk"])
        if request.user.is_authenticated and not self.club.has_member(request.user):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class DiscussionListView(ListView):
    """All topics in a club you are allowed to see."""

    template_name = "community/discussion_list.html"
    context_object_name = "discussions"
    paginate_by = 15

    def dispatch(self, request, *args, **kwargs):
        self.club = get_object_or_404(visible_clubs(request.user), pk=kwargs["club_pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return self.club.discussions.select_related("author").annotate(comment_total=Count("comments")).order_by("-is_pinned", "-created_at")

    def get_context_data(self, **kwargs):
        return super().get_context_data(club=self.club, is_member=self.club.has_member(self.request.user), **kwargs)


class DiscussionDetailView(FormMixin, DetailView):
    """A topic with its comments. The new comment form posts here too."""

    template_name = "community/discussion_detail.html"
    context_object_name = "discussion"
    form_class = CommentForm

    def get_queryset(self):
        clubs = visible_clubs(self.request.user)
        return Discussion.objects.filter(club__in=clubs).select_related("club", "author")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context["comments"] = self.object.comments.select_related("author", "author__profile")
        context["is_member"] = self.object.club.has_member(user)
        context["can_manage"] = user.is_authenticated and self.object.can_be_managed_by(user)
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not self.object.club.has_member(request.user):
            raise PermissionDenied
        form = self.get_form()
        if form.is_valid():
            form.instance.discussion, form.instance.author = self.object, request.user
            form.save()
            messages.success(request, "Коментарът е добавен.")
            return redirect(self.object)
        return self.form_invalid(form)


class DiscussionCreateView(ClubMemberRequiredMixin, SuccessMessageMixin, CreateView):
    """New topic. Club members only."""

    model = Discussion
    form_class = DiscussionForm
    template_name = "community/discussion_form.html"
    success_message = "Темата е публикувана."

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "club": self.club}

    def form_valid(self, form):
        form.instance.club = self.club
        form.instance.author = self.request.user
        return super().form_valid(form)


class DiscussionUpdateView(OwnerOrModeratorRequiredMixin, SuccessMessageMixin, UpdateView):
    """Edit a topic: the author or a librarian."""

    model = Discussion
    form_class = DiscussionForm
    template_name = "community/discussion_form.html"
    success_message = "Темата е обновена."


class DiscussionDeleteView(OwnerOrModeratorRequiredMixin, SuccessMessageOnDeleteMixin, DeleteView):
    """Delete a topic after confirming: the author or a librarian."""

    model = Discussion
    template_name = "community/discussion_confirm_delete.html"
    success_message = "Темата е изтрита."

    def get_success_url(self):
        return self.object.club.get_absolute_url()
