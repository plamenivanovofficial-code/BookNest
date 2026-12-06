from django.contrib import admin
from .models import Listing, LoanRequest

@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ("book", "owner", "city", "condition", "status", "created_at")
    list_filter = ("status", "condition", "city")
    search_fields = ("book__title", "owner__username")

@admin.register(LoanRequest)
class LoanRequestAdmin(admin.ModelAdmin):
    list_display = ("listing", "requester", "status", "requested_at", "due_date")
    list_filter = ("status",)
