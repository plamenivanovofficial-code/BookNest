from django.urls import path
from .views import (
    ListingListView, ListingDetailView, ListingCreateView, ListingUpdateView,
    ListingDeleteView, LoanRequestCreateView, MyLoanRequestsView,
    IncomingLoanRequestsView, LoanRequestDecisionView,
)

app_name = "lending"

urlpatterns = [
    path("", ListingListView.as_view(), name="listing_list"),
    path("add/", ListingCreateView.as_view(), name="listing_create"),
    path("<int:pk>/", ListingDetailView.as_view(), name="listing_detail"),
    path("<int:pk>/edit/", ListingUpdateView.as_view(), name="listing_update"),
    path("<int:pk>/delete/", ListingDeleteView.as_view(), name="listing_delete"),
    path("<int:listing_pk>/request/", LoanRequestCreateView.as_view(), name="loan_request_create"),
    path("my-requests/", MyLoanRequestsView.as_view(), name="my_requests"),
    path("incoming/", IncomingLoanRequestsView.as_view(), name="incoming_requests"),
    path("requests/<int:pk>/<str:decision>/", LoanRequestDecisionView.as_view(), name="loan_request_decision"),
]
