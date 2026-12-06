"""Admin for the catalog."""

from django.contrib import admin

from .models import Author, Book, Genre, Review, ShelfItem


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    """Authors, with search."""

    list_display = ("name", "birth_year")
    search_fields = ("name",)


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    """Genres. The slug fills itself in from the name."""

    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


class ReviewInline(admin.TabularInline):
    """A book's reviews, right on its admin page."""

    model = Review
    extra = 0
    fields = ("user", "rating", "title")
    readonly_fields = ("user",)


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    """Books with their rating. The rating is read-only, Celery does that math."""

    list_display = ("title", "added_by", "published_year", "average_rating", "reviews_count", "created_at")
    search_fields = ("title", "isbn", "authors__name")
    list_filter = ("genres", "published_year")
    filter_horizontal = ("authors", "genres")
    readonly_fields = ("average_rating", "reviews_count", "created_at", "updated_at")
    inlines = (ReviewInline,)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """All reviews in one place, for moderating."""

    list_display = ("book", "user", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("book__title", "user__username", "body")


@admin.register(ShelfItem)
class ShelfItemAdmin(admin.ModelAdmin):
    """Everybody's shelves. Who reads what."""

    list_display = ("user", "book", "status", "finished_on")
    list_filter = ("status",)
