from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.shortcuts import redirect
from .models import Listing, LoanRequest
from .forms import ListingForm, LoanRequestForm


class ListingListView(ListView):
    model = Listing
    template_name = "lending/listing_list.html"
    context_object_name = "listings"
    paginate_by = 12

    def get_queryset(self):
        qs = Listing.objects.filter(status=Listing.Status.AVAILABLE).select_related("book", "owner")
        city = self.request.GET.get("city", "").strip()
        q = self.request.GET.get("q", "").strip()
        if city:
            qs = qs.filter(city__icontains=city)
        if q:
            qs = qs.filter(Q(book__title__icontains=q) | Q(description__icontains=q))
        return qs


class ListingDetailView(DetailView):
    model = Listing
    template_name = "lending/listing_detail.html"
    context_object_name = "listing"


class ListingCreateView(LoginRequiredMixin, CreateView):
    model = Listing
    form_class = ListingForm
    template_name = "lending/listing_form.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("lending:listing_detail", kwargs={"pk": self.object.pk})


class ListingOwnerMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.get_object().owner_id == self.request.user.id or self.request.user.is_staff


class ListingUpdateView(ListingOwnerMixin, UpdateView):
    model = Listing
    form_class = ListingForm
    template_name = "lending/listing_form.html"

    def get_success_url(self):
        return reverse("lending:listing_detail", kwargs={"pk": self.object.pk})


class ListingDeleteView(ListingOwnerMixin, DeleteView):
    model = Listing
    template_name = "lending/listing_confirm_delete.html"
    success_url = "/lending/"


class LoanRequestCreateView(LoginRequiredMixin, CreateView):
    model = LoanRequest
    form_class = LoanRequestForm
    template_name = "lending/loan_request_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.listing = get_object_or_404(Listing, pk=kwargs["listing_pk"], status=Listing.Status.AVAILABLE)
        if self.listing.owner_id == request.user.id:
            messages.error(request, "Не можеш да заявиш собствената си обява.")
            return redirect("lending:listing_detail", pk=self.listing.pk)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.listing = self.listing
        form.instance.requester = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("lending:my_requests")


class MyLoanRequestsView(LoginRequiredMixin, ListView):
    model = LoanRequest
    template_name = "lending/my_requests.html"
    context_object_name = "requests"

    def get_queryset(self):
        return LoanRequest.objects.filter(requester=self.request.user).select_related("listing", "listing__book")


class IncomingLoanRequestsView(LoginRequiredMixin, ListView):
    model = LoanRequest
    template_name = "lending/incoming_requests.html"
    context_object_name = "requests"

    def get_queryset(self):
        return LoanRequest.objects.filter(listing__owner=self.request.user).select_related("listing", "requester")


class LoanRequestDecisionView(LoginRequiredMixin, View):
    def post(self, request, pk, decision):
        loan = get_object_or_404(LoanRequest.objects.select_related("listing"), pk=pk)
        if loan.listing.owner_id != request.user.id and not request.user.is_staff:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        if loan.status != LoanRequest.Status.PENDING:
            messages.error(request, "Тази заявка вече е обработена.")
        elif decision == "approve":
            loan.status = LoanRequest.Status.APPROVED
            loan.listing.status = Listing.Status.RESERVED
            loan.listing.save(update_fields=["status"])
            loan.save(update_fields=["status"])
            messages.success(request, "Заявката е одобрена.")
        elif decision == "decline":
            loan.status = LoanRequest.Status.DECLINED
            loan.save(update_fields=["status"])
            messages.success(request, "Заявката е отказана.")
        else:
            messages.error(request, "Невалидно действие.")
        return redirect("lending:incoming_requests")
