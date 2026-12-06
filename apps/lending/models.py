from django.conf import settings
from django.db import models
from django.utils import timezone


class Listing(models.Model):
    class Condition(models.TextChoices):
        NEW = "new", "Нова"
        VERY_GOOD = "very_good", "Много добро"
        GOOD = "good", "Добро"
        ACCEPTABLE = "acceptable", "Приемливо"

    class Status(models.TextChoices):
        AVAILABLE = "available", "Свободна"
        RESERVED = "reserved", "Резервирана"
        CLOSED = "closed", "Затворена"

    book = models.ForeignKey("catalog.Book", on_delete=models.CASCADE, related_name="listings")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="listings")
    description = models.TextField(max_length=1200, blank=True)
    condition = models.CharField(max_length=20, choices=Condition.choices, default=Condition.GOOD)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    city = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.book} — {self.owner}"


class LoanRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Чакаща"
        APPROVED = "approved", "Одобрена"
        DECLINED = "declined", "Отказана"
        RETURNED = "returned", "Върната"
        CANCELLED = "cancelled", "Отказана от заявителя"

    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="loan_requests")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="loan_requests")
    message = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ("-requested_at",)
        constraints = [models.UniqueConstraint(fields=("listing", "requester"), name="unique_loan_request_per_user_listing")]

    def __str__(self):
        return f"Заявка: {self.listing} / {self.requester}"
