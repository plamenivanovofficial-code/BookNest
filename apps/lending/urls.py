from django.urls import path

from . import views

app_name = "lending"

urlpatterns = [
    path("", views.ListingListView.as_view(), name="listing_list"),
    path("add/", views.ListingCreateView.as_view(), name="listing_create"),
    path("mine/", views.MyListingsView.as_view(), name="my_listings"),
    path("<int:pk>/", views.ListingDetailView.as_view(), name="listing_detail"),
    path("<int:pk>/edit/", views.ListingUpdateView.as_view(), name="listing_update"),
    path("<int:pk>/delete/", views.ListingDeleteView.as_view(), name="listing_delete"),
    path("<int:listing_pk>/request/", views.LoanRequestCreateView.as_view(), name="loan_request_create"),
    path("my-requests/", views.MyLoanRequestsView.as_view(), name="my_requests"),
    path("incoming/", views.IncomingLoanRequestsView.as_view(), name="incoming_requests"),
    path("requests/<int:pk>/<slug:action>/", views.LoanRequestActionView.as_view(), name="loan_request_action"),
]
