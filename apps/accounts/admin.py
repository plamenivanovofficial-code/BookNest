"""Admin for users and profiles. The boss sees everything here."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Profile, User


class ProfileInline(admin.StackedInline):
    """Edit the profile right on the user page, no extra clicking around."""

    model = Profile
    can_delete = False


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """The stock user admin, plus favorite genres, reading goal and a groups column."""

    inlines = (ProfileInline,)
    list_display = ("username", "email", "is_staff", "group_names", "date_joined")
    list_filter = BaseUserAdmin.list_filter + ("groups",)
    fieldsets = BaseUserAdmin.fieldsets + (("Читателски профил", {"fields": ("favorite_genres", "reading_goal")}),)
    filter_horizontal = BaseUserAdmin.filter_horizontal + ("favorite_genres",)

    @admin.display(description="Групи")
    def group_names(self, obj):
        return ", ".join(g.name for g in obj.groups.all())


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """Every reader in one list. The search box helps once there are a lot of us."""

    list_display = ("user", "display_name", "location", "is_private", "created_at")
    search_fields = ("user__username", "display_name", "location")
    list_filter = ("is_private",)
