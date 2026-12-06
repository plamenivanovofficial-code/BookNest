"""Site-wide pages that don't belong to one app."""

from django.db.models import Count
from django.views.generic import TemplateView

from apps.catalog.models import Book, Genre
from apps.community.models import ReadingClub
from apps.lending.models import Listing


class HomeView(TemplateView):
    """The home page, with live data from all apps."""

    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            latest_books=Book.objects.with_relations().order_by("-created_at")[:10],
            top_books=Book.objects.with_relations().top_rated()[:4],
            fresh_listings=Listing.objects.available().select_related("book", "owner")[:4],
            popular_clubs=ReadingClub.objects.filter(is_private=False)
            .annotate(member_total=Count("members"))
            .order_by("-member_total")[:3],
            genres=Genre.objects.annotate(total=Count("books")).filter(total__gt=0).order_by("-total")[:8],
            stats={
                "books": Book.objects.count(),
                "listings": Listing.objects.available().count(),
                "clubs": ReadingClub.objects.count(),
            },
        )
        return context


class AboutView(TemplateView):
    """Static "how it works" page."""

    template_name = "about.html"
