"""Lending listings and the whole life of a loan request."""

from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.core.models import OwnedModel, TimeStampedModel

MAX_LOAN_DAYS = 60


class ListingQuerySet(models.QuerySet):
    """Handy queries for listings."""

    def available(self):
        return self.filter(status=Listing.Status.AVAILABLE)


class Listing(OwnedModel, TimeStampedModel):
    """A real book someone is happy to lend."""

    class Condition(models.TextChoices):
        """What shape the book is in."""

        NEW = "new", "Нова"
        VERY_GOOD = "very_good", "Много добро"
        GOOD = "good", "Добро"
        ACCEPTABLE = "acceptable", "Приемливо"

    class Status(models.TextChoices):
        """Where it is right now."""

        AVAILABLE = "available", "Свободна"
        RESERVED = "reserved", "Заета"
        CLOSED = "closed", "Затворена"

    book = models.ForeignKey("catalog.Book", on_delete=models.CASCADE, related_name="listings", verbose_name="Книга")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="listings")
    description = models.TextField(max_length=1200, blank=True, verbose_name="Условия")
    condition = models.CharField(max_length=20, choices=Condition.choices, default=Condition.GOOD, verbose_name="Състояние")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE, verbose_name="Статус")
    city = models.CharField(max_length=100, verbose_name="Град")
    max_days = models.PositiveSmallIntegerField(default=30, verbose_name="Максимален срок (дни)")

    objects = ListingQuerySet.as_manager()

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "обява"
        verbose_name_plural = "обяви"
        constraints = [
            models.CheckConstraint(condition=models.Q(max_days__gte=1, max_days__lte=MAX_LOAN_DAYS), name="listing_max_days_range"),
        ]

    def __str__(self):
        return f"{self.book} — {self.owner}"

    def get_absolute_url(self):
        return reverse("lending:listing_detail", kwargs={"pk": self.pk})

    def clean(self):
        super().clean()
        if self.city:
            self.city = self.city.strip().title()
        if self.max_days and not 1 <= self.max_days <= MAX_LOAN_DAYS:
            raise ValidationError({"max_days": f"Срокът трябва да е между 1 и {MAX_LOAN_DAYS} дни."})

    @property
    def is_available(self):
        return self.status == self.Status.AVAILABLE


class LoanRequest(TimeStampedModel):
    """A request to borrow. Status changes only through the methods below, never by hand."""

    class Status(models.TextChoices):
        """Where it is right now."""

        PENDING = "pending", "Чакаща"
        APPROVED = "approved", "Одобрена"
        DECLINED = "declined", "Отказана"
        RETURNED = "returned", "Върната"
        CANCELLED = "cancelled", "Оттеглена"

    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="loan_requests")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="loan_requests")
    message = models.CharField(max_length=500, blank=True, verbose_name="Съобщение")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    due_date = models.DateField(null=True, blank=True, verbose_name="Връщане до")
    reminder_sent = models.BooleanField(default=False, editable=False)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "заявка за заемане"
        verbose_name_plural = "заявки за заемане"
        constraints = [
            models.UniqueConstraint(
                fields=("listing", "requester"),
                condition=models.Q(status="pending"),
                name="one_pending_request_per_listing",
            )
        ]

    def __str__(self):
        return f"Заявка: {self.listing} / {self.requester}"

    def clean(self):
        super().clean()
        if self.due_date:
            today = timezone.localdate()
            if self.due_date <= today:
                raise ValidationError({"due_date": "Датата за връщане трябва да е в бъдещето."})
            limit = self.listing.max_days if self.listing_id else MAX_LOAN_DAYS
            if self.due_date > today + timedelta(days=limit):
                raise ValidationError({"due_date": f"Собственикът позволява най-много {limit} дни."})

    @property
    def is_overdue(self):
        return self.status == self.Status.APPROVED and self.due_date and self.due_date < timezone.localdate()

    # The state machine. Each move keeps the listing status in sync with the loan.
    def approve(self):
        self._require(self.Status.PENDING)
        self.status = self.Status.APPROVED
        if not self.due_date:
            self.due_date = timezone.localdate() + timedelta(days=self.listing.max_days)
        self.save(update_fields=["status", "due_date", "updated_at"])
        self.listing.status = Listing.Status.RESERVED
        self.listing.save(update_fields=["status", "updated_at"])
        # Sorry everyone else, this copy is taken now.
        self.listing.loan_requests.filter(status=self.Status.PENDING).exclude(pk=self.pk).update(status=self.Status.DECLINED)

    def decline(self):
        self._require(self.Status.PENDING)
        self.status = self.Status.DECLINED
        self.save(update_fields=["status", "updated_at"])

    def cancel(self):
        self._require(self.Status.PENDING)
        self.status = self.Status.CANCELLED
        self.save(update_fields=["status", "updated_at"])

    def mark_returned(self):
        self._require(self.Status.APPROVED)
        self.status = self.Status.RETURNED
        self.save(update_fields=["status", "updated_at"])
        self.listing.status = Listing.Status.AVAILABLE
        self.listing.save(update_fields=["status", "updated_at"])

    def _require(self, expected):
        if self.status != expected:
            raise InvalidTransition(f"Заявката е „{self.get_status_display()}“ и не може да бъде променена така.")


class InvalidTransition(Exception):
    """Raised on impossible moves, like returning a book you never got."""
