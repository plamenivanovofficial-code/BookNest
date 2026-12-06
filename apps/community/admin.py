from django.contrib import admin
from .models import ReadingClub, Discussion

@admin.register(ReadingClub)
class ReadingClubAdmin(admin.ModelAdmin):
    list_display = ("name", "created_by", "is_private", "created_at")
    list_filter = ("is_private",)
    search_fields = ("name", "description")

@admin.register(Discussion)
class DiscussionAdmin(admin.ModelAdmin):
    list_display = ("title", "club", "author", "created_at")
    search_fields = ("title", "body")
