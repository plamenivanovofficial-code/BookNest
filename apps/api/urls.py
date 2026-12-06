from django.urls import path
from .views import BookListAPIView, BookDetailAPIView, ListingListCreateAPIView

app_name = "api"

urlpatterns = [
    path("books/", BookListAPIView.as_view(), name="book_list"),
    path("books/<int:pk>/", BookDetailAPIView.as_view(), name="book_detail"),
    path("listings/", ListingListCreateAPIView.as_view(), name="listing_list_create"),
]
