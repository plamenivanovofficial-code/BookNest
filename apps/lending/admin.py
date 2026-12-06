"""Admin for lending."""

from django.contrib import admin

from .models import Listing, LoanRequest


class LoanRequestInline(admin.TabularInline):
    """Requests shown right inside the listing."""

    model = LoanRequest
    extra = 0
    fields = ("requester", "status", "due_date")


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    """All listings, with filters for status, condition and city."""

    list_display = ("book", "owner", "city", "condition", "status", "created_at")
    list_filter = ("status", "condition", "city")
    search_fields = ("book__title", "owner__username")
    inlines = (LoanRequestInline,)


@admin.register(LoanRequest)
class LoanRequestAdmin(admin.ModelAdmin):
    """All requests and whether a reminder went out."""

    list_display = ("listing", "requester", "status", "created_at", "due_date", "reminder_sent")
    list_filter = ("status", "reminder_sent")
    search_fields = ("listing__book__title", "requester__username")
