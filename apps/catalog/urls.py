from django.urls import path
from .views import (
    BookListView, BookDetailView, BookCreateView, BookUpdateView, BookDeleteView,
    ReviewCreateView, ReviewUpdateView, ReviewDeleteView,
)

app_name = "catalog"

urlpatterns = [
    path("", BookListView.as_view(), name="book_list"),
    path("books/add/", BookCreateView.as_view(), name="book_create"),
    path("books/<int:pk>/", BookDetailView.as_view(), name="book_detail"),
    path("books/<int:pk>/edit/", BookUpdateView.as_view(), name="book_update"),
    path("books/<int:pk>/delete/", BookDeleteView.as_view(), name="book_delete"),
    path("books/<int:book_pk>/reviews/add/", ReviewCreateView.as_view(), name="review_create"),
    path("reviews/<int:pk>/edit/", ReviewUpdateView.as_view(), name="review_update"),
    path("reviews/<int:pk>/delete/", ReviewDeleteView.as_view(), name="review_delete"),
]
