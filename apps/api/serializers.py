from rest_framework import serializers
from apps.catalog.models import Book, Author, Genre
from apps.lending.models import Listing


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ("id", "name")


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ("id", "name")


class BookSerializer(serializers.ModelSerializer):
    authors = AuthorSerializer(many=True, read_only=True)
    genres = GenreSerializer(many=True, read_only=True)

    class Meta:
        model = Book
        fields = ("id", "title", "authors", "genres", "description", "isbn", "published_year", "created_at")


class ListingSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source="book.title", read_only=True)
    owner_username = serializers.CharField(source="owner.username", read_only=True)

    class Meta:
        model = Listing
        fields = ("id", "book", "book_title", "owner_username", "description", "condition", "status", "city", "created_at")
        read_only_fields = ("owner_username", "status", "created_at")
