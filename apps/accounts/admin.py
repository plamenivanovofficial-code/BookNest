from django.contrib import admin
from .models import Profile

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "display_name", "location", "is_private", "created_at")
    search_fields = ("user__username", "display_name", "location")
