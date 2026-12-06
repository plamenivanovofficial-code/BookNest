"""Tiny factories so the tests don't have to build users and books by hand every time."""

from django.contrib.auth import get_user_model

from apps.catalog.models import Author, Book, Genre
from apps.lending.models import Listing

PASSWORD = "Str0ng-pass-for-tests"


def make_user(username="reader", **extra):
    return get_user_model().objects.create_user(
        username=username, email=f"{username}@example.com", password=PASSWORD, **extra
    )


def make_book(title="Под игото", author="Иван Вазов", added_by=None, genre=None):
    book = Book.objects.create(title=title, added_by=added_by)
    book.authors.add(Author.objects.get_or_create(name=author)[0])
    if genre:
        book.genres.add(Genre.objects.get_or_create(name=genre, slug=genre.lower())[0])
    return book


def make_listing(book, owner, **extra):
    return Listing.objects.create(book=book, owner=owner, city=extra.pop("city", "София"), **extra)
