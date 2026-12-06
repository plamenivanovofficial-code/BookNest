"""Serializers: models in, JSON out, and a sanity check on whatever people send us."""

from django.utils import timezone
from rest_framework import serializers

from apps.catalog.models import Author, Book, Genre, Review
from apps.lending.models import Listing
from apps.notifications.models import Notification


class AuthorSerializer(serializers.ModelSerializer):
    """Short author version that sits inside a book."""

    class Meta:
        model = Author
        fields = ("id", "name", "birth_year")


class GenreSerializer(serializers.ModelSerializer):
    """Genre plus its slug, for filtering."""

    class Meta:
        model = Genre
        fields = ("id", "name", "slug")


class BookSerializer(serializers.ModelSerializer):
    """Read-only book with authors, genres and the ready-made rating."""

    authors = AuthorSerializer(many=True, read_only=True)
    genres = GenreSerializer(many=True, read_only=True)
    url = serializers.SerializerMethodField()

    class Meta:
        model = Book
        fields = (
            "id", "title", "authors", "genres", "description", "isbn", "published_year", "pages",
            "average_rating", "reviews_count", "url", "created_at",
        )

    def get_url(self, obj):
        return obj.get_absolute_url()


class ReviewSerializer(serializers.ModelSerializer):
    """Reviews over the API. The user comes from the request, not the JSON, so no writing in someone else's name."""

    user = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Review
        fields = ("id", "book", "user", "rating", "title", "body", "created_at", "updated_at")
        read_only_fields = ("created_at", "updated_at")

    def validate_body(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Отзивът трябва да е поне 10 символа.")
        return value.strip()

    def validate(self, attrs):
        request = self.context["request"]
        book = attrs.get("book")
        if self.instance is None and Review.objects.filter(book=book, user=request.user).exists():
            raise serializers.ValidationError("Вече имаш отзив за тази книга.")
        if self.instance is not None and book and book != self.instance.book:
            raise serializers.ValidationError({"book": "Книгата на отзива не може да се сменя."})
        return attrs


class ListingSerializer(serializers.ModelSerializer):
    """Listings over the API. Owner and status are not up to the client, no matter how hard it tries."""

    book_title = serializers.CharField(source="book.title", read_only=True)
    owner = serializers.CharField(source="owner.username", read_only=True)

    class Meta:
        model = Listing
        fields = ("id", "book", "book_title", "owner", "description", "condition", "status", "city", "max_days", "created_at")
        read_only_fields = ("status", "created_at")

    def validate_max_days(self, value):
        if not 1 <= value <= 60:
            raise serializers.ValidationError("Срокът трябва да е между 1 и 60 дни.")
        return value


class NotificationSerializer(serializers.ModelSerializer):
    """Read-only notification. ``age`` is how many seconds ago it was born."""

    age = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = ("id", "kind", "title", "message", "url", "is_read", "created_at", "age")
        read_only_fields = fields

    def get_age(self, obj):
        return int((timezone.now() - obj.created_at).total_seconds())
