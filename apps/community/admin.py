"""Admin for the reading clubs."""

from django.contrib import admin

from .models import Comment, Discussion, ReadingClub


@admin.register(ReadingClub)
class ReadingClubAdmin(admin.ModelAdmin):
    """Clubs, with the nice two-column member picker."""

    list_display = ("name", "created_by", "is_private", "created_at")
    list_filter = ("is_private",)
    search_fields = ("name", "description")
    filter_horizontal = ("members",)


class CommentInline(admin.TabularInline):
    """Comments shown inside the topic."""

    model = Comment
    extra = 0


@admin.register(Discussion)
class DiscussionAdmin(admin.ModelAdmin):
    """All topics, for moderating."""

    list_display = ("title", "club", "author", "is_pinned", "created_at")
    list_filter = ("is_pinned", "club")
    search_fields = ("title", "body")
    inlines = (CommentInline,)
