"""Views for listings and loan requests."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnerOrModeratorRequiredMixin, SuccessMessageOnDeleteMixin

from .forms import ListingForm, LoanRequestForm, LoanStatusFilterForm
from .models import InvalidTransition, Listing, LoanRequest


class ListingListView(ListView):
    """Free books, with search, city and condition filters."""

    template_name = "lending/listing_list.html"
    context_object_name = "listings"
    paginate_by = 12

    def get_queryset(self):
        qs = Listing.objects.available().select_related("book", "owner").prefetch_related("book__authors")
        city = self.request.GET.get("city", "").strip()
        q = self.request.GET.get("q", "").strip()
        condition = self.request.GET.get("condition", "")
        if city:
            qs = qs.filter(city__icontains=city)
        if q:
            qs = qs.filter(Q(book__title__icontains=q) | Q(book__authors__name__icontains=q)).distinct()
        if condition in Listing.Condition.values:
            qs = qs.filter(condition=condition)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["conditions"] = Listing.Condition.choices
        context["cities"] = Listing.objects.available().values_list("city", flat=True).distinct().order_by("city")[:12]
        return context


class ListingDetailView(DetailView):
    """The listing: a request button, or edit buttons if it is yours."""

    template_name = "lending/listing_detail.html"
    context_object_name = "listing"
    queryset = Listing.objects.select_related("book", "owner", "owner__profile")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if user.is_authenticated:
            context["can_manage"] = self.object.can_be_managed_by(user)
            context["my_request"] = self.object.loan_requests.filter(requester=user).first()
        return context


class MyListingsView(LoginRequiredMixin, ListView):
    """All my listings, in any status."""

    template_name = "lending/my_listings.html"
    context_object_name = "listings"

    def get_queryset(self):
        return Listing.objects.filter(owner=self.request.user).select_related("book")


class ListingCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    """New listing. City comes from the profile, book from ?book=<id>, less typing."""

    model = Listing
    form_class = ListingForm
    template_name = "lending/listing_form.html"
    success_message = "Обявата е публикувана."

    def get_initial(self):
        initial = super().get_initial()
        if "book" in self.request.GET:
            initial["book"] = self.request.GET["book"]
        profile = getattr(self.request.user, "profile", None)
        if profile and profile.location:
            initial["city"] = profile.location
        return initial

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "owner": self.request.user}

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class ListingUpdateView(OwnerOrModeratorRequiredMixin, SuccessMessageMixin, UpdateView):
    """Edit a listing: the owner or a librarian."""

    model = Listing
    form_class = ListingForm
    template_name = "lending/listing_form.html"
    success_message = "Обявата е обновена."


class ListingDeleteView(OwnerOrModeratorRequiredMixin, SuccessMessageOnDeleteMixin, DeleteView):
    """Delete a listing after confirming: the owner or a librarian."""

    model = Listing
    template_name = "lending/listing_confirm_delete.html"
    success_url = reverse_lazy("lending:my_listings")
    success_message = "Обявата е изтрита."


class LoanRequestCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    """Ask for a book. Not your own, not a taken one, and not twice."""

    model = LoanRequest
    form_class = LoanRequestForm
    template_name = "lending/loan_request_form.html"
    success_url = reverse_lazy("lending:my_requests")
    success_message = "Заявката е изпратена. Ще получиш известие, когато собственикът отговори."

    def dispatch(self, request, *args, **kwargs):
        self.listing = get_object_or_404(Listing.objects.select_related("book", "owner"), pk=kwargs["listing_pk"])
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)
        if not self.listing.is_available:
            messages.error(request, "Тази книга вече е заета.")
            return redirect(self.listing)
        if self.listing.owner_id == request.user.id:
            messages.error(request, "Не можеш да заявиш собствената си книга.")
            return redirect(self.listing)
        if self.listing.loan_requests.filter(requester=request.user, status=LoanRequest.Status.PENDING).exists():
            messages.info(request, "Вече имаш чакаща заявка за тази книга.")
            return redirect("lending:my_requests")
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "listing": self.listing}

    def form_valid(self, form):
        form.instance.listing = self.listing
        form.instance.requester = self.request.user
        return super().form_valid(form)


class LoanRequestListMixin(LoginRequiredMixin):
    """Shared status filter for both request lists."""

    def filter_by_status(self, qs):
        self.filter_form = LoanStatusFilterForm(self.request.GET or None)
        if self.filter_form.is_valid() and self.filter_form.cleaned_data["status"]:
            qs = qs.filter(status=self.filter_form.cleaned_data["status"])
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.filter_form
        return context


class MyLoanRequestsView(LoanRequestListMixin, ListView):
    """Requests I sent."""

    template_name = "lending/my_requests.html"
    context_object_name = "requests"

    def get_queryset(self):
        qs = LoanRequest.objects.filter(requester=self.request.user).select_related("listing__book", "listing__owner")
        return self.filter_by_status(qs)


class IncomingLoanRequestsView(LoanRequestListMixin, ListView):
    """Requests for my listings, with approve, decline and returned buttons."""

    template_name = "lending/incoming_requests.html"
    context_object_name = "requests"

    def get_queryset(self):
        qs = LoanRequest.objects.filter(listing__owner=self.request.user).select_related("listing__book", "requester")
        return self.filter_by_status(qs)


class LoanRequestActionView(LoginRequiredMixin, View):
    """Moves a request along: approve, decline, returned, cancel. POST only and only by the right person."""

    # action -> (method on the model, who may do it, success message)
    ACTIONS = {
        "approve": ("approve", "owner", "Заявката е одобрена. Книгата е маркирана като заета."),
        "decline": ("decline", "owner", "Заявката е отказана."),
        "returned": ("mark_returned", "owner", "Книгата е върната и отново е свободна."),
        "cancel": ("cancel", "requester", "Заявката е оттеглена."),
    }

    def post(self, request, pk, action):
        if action not in self.ACTIONS:
            raise PermissionDenied
        method, actor, success = self.ACTIONS[action]
        loan = get_object_or_404(LoanRequest.objects.select_related("listing"), pk=pk)
        allowed_user_id = loan.listing.owner_id if actor == "owner" else loan.requester_id
        if allowed_user_id != request.user.id:
            raise PermissionDenied
        try:
            getattr(loan, method)()
            messages.success(request, success)
        except InvalidTransition as exc:
            messages.error(request, str(exc))
        target = "lending:incoming_requests" if actor == "owner" else "lending:my_requests"
        return redirect(target)
