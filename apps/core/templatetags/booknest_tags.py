from django import template
from django.urls import NoReverseMatch, reverse
from django.utils.html import format_html

register = template.Library()


@register.filter
def stars(value, max_stars=5):
    """Turns a number into stars: 3.6 -> ★★★★☆. Rounding is generous."""
    try:
        rating = round(float(value or 0))
    except (TypeError, ValueError):
        rating = 0
    rating = max(0, min(int(max_stars), rating))
    return "★" * rating + "☆" * (int(max_stars) - rating)


@register.filter
def initials(value):
    """Up to two initials for the avatar circle: 'Ivan Petrov' -> 'IP'."""
    parts = str(value or "").split()
    return "".join(p[0] for p in parts[:2]).upper() or "?"


@register.filter
def bg_plural(count, forms_):
    """Bulgarian singular vs plural, since Django's pluralize only speaks English: {{ n|bg_plural:"книга,книги" }}."""
    singular, _, plural = forms_.partition(",")
    try:
        return singular if int(count) == 1 else plural
    except (TypeError, ValueError):
        return plural


@register.simple_tag(takes_context=True)
def active(context, url_name, css_class="active"):
    """Highlights the navbar link of the section you are in."""
    request = context.get("request")
    if request is None:
        return ""
    try:
        path = reverse(url_name)
    except NoReverseMatch:
        return ""
    if path == "/":
        return css_class if request.path == "/" else ""
    return css_class if request.path.startswith(path) else ""


@register.inclusion_tag("partials/rating_badge.html")
def rating_badge(book):
    """Stars plus review count for a book, in one tidy tag."""
    return {"average": book.average_rating, "count": book.reviews_count}


@register.simple_tag
def status_badge(obj):
    """Colored badge for anything with a ``status`` field. Green good, red bad."""
    return format_html('<span class="badge badge-{}">{}</span>', obj.status, obj.get_status_display())


@register.filter
def cover_hue(pk, variants=6):
    """Picks a cover color for books without a cover. Same book, same color, every time."""
    try:
        return int(pk) % int(variants)
    except (TypeError, ValueError):
        return 0
