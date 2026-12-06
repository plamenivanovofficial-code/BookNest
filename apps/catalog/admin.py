from django.contrib import admin
from .models import Author, Genre, Book, Review

admin.site.register(Author)
admin.site.register(Genre)

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "added_by", "published_year", "created_at")
    search_fields = ("title", "isbn", "authors__name")
    list_filter = ("genres", "published_year")

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("book", "user", "rating", "created_at")
    list_filter = ("rating",)
