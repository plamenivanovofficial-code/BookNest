from django.urls import path

from . import views

app_name = "community"

urlpatterns = [
    path("clubs/", views.ReadingClubListView.as_view(), name="club_list"),
    path("clubs/create/", views.ReadingClubCreateView.as_view(), name="club_create"),
    path("clubs/<int:pk>/", views.ReadingClubDetailView.as_view(), name="club_detail"),
    path("clubs/<int:pk>/edit/", views.ReadingClubUpdateView.as_view(), name="club_update"),
    path("clubs/<int:pk>/delete/", views.ReadingClubDeleteView.as_view(), name="club_delete"),
    path("clubs/<int:pk>/membership/", views.ClubMembershipView.as_view(), name="club_membership"),
    path("clubs/<int:club_pk>/discussions/", views.DiscussionListView.as_view(), name="discussion_list"),
    path("clubs/<int:club_pk>/discussions/create/", views.DiscussionCreateView.as_view(), name="discussion_create"),
    path("discussions/<int:pk>/", views.DiscussionDetailView.as_view(), name="discussion_detail"),
    path("discussions/<int:pk>/edit/", views.DiscussionUpdateView.as_view(), name="discussion_update"),
    path("discussions/<int:pk>/delete/", views.DiscussionDeleteView.as_view(), name="discussion_delete"),
]
