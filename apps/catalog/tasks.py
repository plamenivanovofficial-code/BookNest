from celery import shared_task

from .models import Book


@shared_task
def recalculate_book_rating(book_id):
    """A review changed, so the cached average gets recalculated in the background."""
    book = Book.objects.filter(pk=book_id).first()
    if book is None:
        return None
    return float(book.recalculate_rating())


@shared_task
def recalculate_all_ratings():
    """Nightly safety net: recount every rating, just in case something slipped."""
    total = 0
    for book in Book.objects.all().only("pk"):
        book.recalculate_rating()
        total += 1
    return total
