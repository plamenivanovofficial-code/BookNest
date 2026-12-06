from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.BookListView.as_view(), name="book_list"),
    path("top/", views.TopRatedBooksView.as_view(), name="top_rated"),
    path("books/add/", views.BookCreateView.as_view(), name="book_create"),
    path("books/<int:pk>/", views.BookDetailView.as_view(), name="book_detail"),
    path("books/<int:pk>/edit/", views.BookUpdateView.as_view(), name="book_update"),
    path("books/<int:pk>/delete/", views.BookDeleteView.as_view(), name="book_delete"),
    path("books/<int:book_pk>/reviews/add/", views.ReviewCreateView.as_view(), name="review_create"),
    path("books/<int:book_pk>/shelf/", views.ShelfUpdateView.as_view(), name="shelf_update"),
    path("reviews/<int:pk>/edit/", views.ReviewUpdateView.as_view(), name="review_update"),
    path("reviews/<int:pk>/delete/", views.ReviewDeleteView.as_view(), name="review_delete"),
    path("authors/", views.AuthorListView.as_view(), name="author_list"),
    path("authors/<int:pk>/", views.AuthorDetailView.as_view(), name="author_detail"),
    path("shelf/", views.MyShelfView.as_view(), name="my_shelf"),
    path("shelf/<int:pk>/remove/", views.ShelfRemoveView.as_view(), name="shelf_remove"),
]
