"""Catalog models: authors, genres, books, reviews and the personal shelf."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinLengthValidator, MinValueValidator
from django.db import models
from django.db.models import Avg, Count
from django.urls import reverse
from django.utils import timezone

from apps.core.models import OwnedModel, TimeStampedModel
from apps.core.validators import ISBNValidator, MaxFileSizeValidator, validate_not_future_year


class Author(models.Model):
    """The author. One author, many books (and one book, many authors)."""

    name = models.CharField(max_length=160, unique=True, verbose_name="Име")
    biography = models.TextField(blank=True, verbose_name="Биография")
    birth_year = models.SmallIntegerField(
        null=True, blank=True, verbose_name="Година на раждане", validators=[validate_not_future_year]
    )

    class Meta:
        ordering = ("name",)
        verbose_name = "автор"
        verbose_name_plural = "автори"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:author_detail", kwargs={"pk": self.pk})


class Genre(models.Model):
    """A genre. The slug is how URLs and the API find it."""

    name = models.CharField(max_length=80, unique=True, verbose_name="Жанр")
    slug = models.SlugField(max_length=80, unique=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "жанр"
        verbose_name_plural = "жанрове"

    def __str__(self):
        return self.name


class BookQuerySet(models.QuerySet):
    """Handy queries, used as Book.objects.<method>()."""

    def with_relations(self):
        return self.prefetch_related("authors", "genres").select_related("added_by")

    def top_rated(self, minimum_reviews=1):
        return self.filter(reviews_count__gte=minimum_reviews).order_by("-average_rating", "-reviews_count")

    def available_for_lending(self):
        return self.filter(listings__status="available").distinct()


class Book(OwnedModel, TimeStampedModel):
    """A title in the shared catalog. Real copies you can borrow live in Listing."""

    owner_field = "added_by"

    title = models.CharField(max_length=220, validators=[MinLengthValidator(2)], verbose_name="Заглавие")
    authors = models.ManyToManyField(Author, related_name="books", verbose_name="Автори")
    genres = models.ManyToManyField(Genre, related_name="books", blank=True, verbose_name="Жанрове")
    description = models.TextField(blank=True, verbose_name="Описание")
    isbn = models.CharField(
        max_length=17,
        blank=True,
        db_index=True,
        validators=[ISBNValidator()],
        verbose_name="ISBN",
        help_text="10 или 13 цифри, тиретата са позволени.",
    )
    published_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1450), validate_not_future_year],
        verbose_name="Година на издаване",
    )
    pages = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(10000)], verbose_name="Страници"
    )
    cover = models.ImageField(
        upload_to="book_covers/%Y/",
        blank=True,
        null=True,
        validators=[MaxFileSizeValidator(3)],
        verbose_name="Корица",
    )
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="added_books"
    )
    # Cached stats so the catalog doesn't count reviews on every page load. Celery keeps them honest.
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0, editable=False)
    reviews_count = models.PositiveIntegerField(default=0, editable=False)

    objects = BookQuerySet.as_manager()

    class Meta:
        ordering = ("title",)
        verbose_name = "книга"
        verbose_name_plural = "книги"
        indexes = [models.Index(fields=("-average_rating", "-reviews_count"), name="book_rating_idx")]
        constraints = [
            models.UniqueConstraint(
                fields=("isbn",), condition=~models.Q(isbn=""), name="unique_non_empty_isbn"
            ),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("catalog:book_detail", kwargs={"pk": self.pk})

    def clean(self):
        super().clean()
        if self.isbn:
            self.isbn = ISBNValidator.normalize(self.isbn)

    @property
    def authors_display(self):
        return ", ".join(a.name for a in self.authors.all())

    def recalculate_rating(self):
        stats = self.reviews.aggregate(avg=Avg("rating"), total=Count("id"))
        self.average_rating = round(stats["avg"] or 0, 2)
        self.reviews_count = stats["total"]
        self.save(update_fields=["average_rating", "reviews_count"])
        return self.average_rating


class Review(OwnedModel, TimeStampedModel):
    """A review. One person, one book, one review, and the database makes sure of it."""

    owner_field = "user"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reviews", verbose_name="Книга")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="book_reviews")
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)], verbose_name="Оценка"
    )
    title = models.CharField(max_length=120, blank=True, verbose_name="Заглавие")
    body = models.TextField(max_length=2000, validators=[MinLengthValidator(10)], verbose_name="Отзив")

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "отзив"
        verbose_name_plural = "отзиви"
        constraints = [
            models.UniqueConstraint(fields=("book", "user"), name="unique_review_per_user_book"),
            models.CheckConstraint(condition=models.Q(rating__gte=1, rating__lte=5), name="review_rating_1_to_5"),
        ]

    def __str__(self):
        return f"{self.book} — {self.rating}/5"


class ShelfItem(models.Model):
    """A book on your shelf and how far you got with it."""

    class Status(models.TextChoices):
        """Where the book is on your shelf."""

        WANT = "want", "Искам да прочета"
        READING = "reading", "Чета в момента"
        READ = "read", "Прочетена"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shelf_items")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="shelf_items")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.WANT, verbose_name="Статус")
    added_at = models.DateTimeField(auto_now_add=True)
    finished_on = models.DateField(null=True, blank=True, verbose_name="Прочетена на")

    class Meta:
        ordering = ("-added_at",)
        verbose_name = "книга на рафта"
        verbose_name_plural = "рафтове"
        constraints = [models.UniqueConstraint(fields=("user", "book"), name="unique_shelf_item")]

    def __str__(self):
        return f"{self.user} · {self.book} ({self.get_status_display()})"

    def clean(self):
        super().clean()
        if self.status != self.Status.READ:
            self.finished_on = None
        if self.finished_on and self.finished_on > timezone.localdate():
            raise ValidationError({"finished_on": "Датата не може да е в бъдещето."})

    def save(self, *args, **kwargs):
        if self.status == self.Status.READ and not self.finished_on:
            self.finished_on = timezone.localdate()
        if self.status != self.Status.READ:
            self.finished_on = None
        super().save(*args, **kwargs)
