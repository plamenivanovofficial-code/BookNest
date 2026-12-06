from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

app_name = "api"

router = DefaultRouter()
router.register("books", views.BookViewSet, basename="book")
router.register("genres", views.GenreViewSet, basename="genre")
router.register("reviews", views.ReviewViewSet, basename="review")
router.register("listings", views.ListingViewSet, basename="listing")
router.register("notifications", views.NotificationViewSet, basename="notification")

urlpatterns = [
    path("stats/", views.StatsAPIView.as_view(), name="stats"),
    path("", include(router.urls)),
]
