from django.urls import path
from .views import (
    ReadingClubListView, ReadingClubDetailView, ReadingClubCreateView,
    ClubMembershipView, DiscussionListView, DiscussionCreateView,
)

app_name = "community"

urlpatterns = [
    path("clubs/", ReadingClubListView.as_view(), name="club_list"),
    path("clubs/create/", ReadingClubCreateView.as_view(), name="club_create"),
    path("clubs/<int:pk>/", ReadingClubDetailView.as_view(), name="club_detail"),
    path("clubs/<int:pk>/membership/", ClubMembershipView.as_view(), name="club_membership"),
    path("clubs/<int:club_pk>/discussions/", DiscussionListView.as_view(), name="discussion_list"),
    path("clubs/<int:club_pk>/discussions/create/", DiscussionCreateView.as_view(), name="discussion_create"),
]
