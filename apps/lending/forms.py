"""Lending forms."""

from datetime import timedelta

from django import forms
from django.utils import timezone

from apps.core.forms import StyledFormMixin

from .models import MAX_LOAN_DAYS, Listing, LoanRequest


class ListingForm(StyledFormMixin, forms.ModelForm):
    """Offer a book. Once the listing exists, the book is set in stone."""

    class Meta:
        model = Listing
        fields = ("book", "condition", "city", "max_days", "description")
        labels = {"book": "Коя книга предлагаш?"}
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "напр. Предаване на ръка в центъра, пазете корицата."}),
            "city": forms.TextInput(attrs={"placeholder": "напр. Пловдив"}),
            "max_days": forms.NumberInput(attrs={"min": 1, "max": MAX_LOAN_DAYS}),
        }
        help_texts = {"max_days": f"За колко дни най-много даваш книгата (1–{MAX_LOAN_DAYS})."}
        error_messages = {"book": {"required": "Избери книга от каталога."}, "city": {"required": "Посочи град."}}

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner
        if self.instance.pk:
            # No swapping the book under people's feet once the listing is out.
            self.fields["book"].disabled = True
            self.fields["book"].help_text = "Книгата не може да се смени. Създай нова обява."

    def clean(self):
        cleaned = super().clean()
        book = cleaned.get("book")
        if book and self.owner and not self.instance.pk:
            if Listing.objects.available().filter(owner=self.owner, book=book).exists():
                raise forms.ValidationError("Вече имаш свободна обява за тази книга.")
        return cleaned


class LoanRequestForm(StyledFormMixin, forms.ModelForm):
    """Ask for a book. Book and owner are locked, and the return date is capped by the listing."""

    book = forms.CharField(label="Книга", required=False)
    owner = forms.CharField(label="Собственик", required=False)
    disabled_fields = ("book", "owner")

    class Meta:
        model = LoanRequest
        fields = ("book", "owner", "due_date", "message")
        labels = {"due_date": "Ще я върна до", "message": "Съобщение до собственика"}
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "message": forms.Textarea(attrs={"rows": 3, "placeholder": "Здравей! Кога и къде е удобно да се видим?"}),
        }
        help_texts = {"due_date": "По желание. Ако е празно, важи максималният срок на обявата."}

    def __init__(self, *args, listing=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.listing = listing
        if listing:
            self.instance.listing = listing
            self.fields["book"].initial = str(listing.book)
            self.fields["owner"].initial = listing.owner.username
            today = timezone.localdate()
            self.fields["due_date"].widget.attrs.update(
                min=(today + timedelta(days=1)).isoformat(), max=(today + timedelta(days=listing.max_days)).isoformat()
            )


class LoanStatusFilterForm(StyledFormMixin, forms.Form):
    """Filter requests by status."""

    status = forms.ChoiceField(choices=[("", "Всички")] + LoanRequest.Status.choices, required=False)
