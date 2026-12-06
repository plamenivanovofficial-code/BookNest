"""Catalog forms."""

from django import forms

from apps.core.forms import StyledFormMixin

from .models import Book, Genre, Review, ShelfItem


class BookForm(StyledFormMixin, forms.ModelForm):
    """Add or edit a book. Won't let the same title by the same author in twice."""

    class Meta:
        model = Book
        fields = ("title", "authors", "genres", "description", "isbn", "published_year", "pages", "cover")
        labels = {"authors": "Автор(и)", "cover": "Корица (по желание)"}
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "напр. Под игото"}),
            "authors": forms.SelectMultiple(attrs={"size": 6}),
            "genres": forms.CheckboxSelectMultiple(),
            "description": forms.Textarea(attrs={"rows": 5, "placeholder": "За какво е книгата? Без спойлери."}),
            "isbn": forms.TextInput(attrs={"placeholder": "978-954-..."}),
            "published_year": forms.NumberInput(attrs={"placeholder": "напр. 1894"}),
            "pages": forms.NumberInput(attrs={"placeholder": "напр. 320"}),
        }
        help_texts = {
            "authors": "Задръж Ctrl (Cmd на Mac), за да избереш няколко автора.",
            "cover": "JPG или PNG до 3 MB. Качвай само корици, които имаш право да използваш.",
        }
        error_messages = {
            "title": {"required": "Заглавието е задължително.", "min_length": "Заглавието е твърде кратко."},
            "authors": {"required": "Избери поне един автор."},
            "published_year": {"min_value": "Печатните книги започват след 1450 г."},
        }

    def clean_title(self):
        return " ".join(self.cleaned_data["title"].split())

    def clean(self):
        cleaned = super().clean()
        title, authors = cleaned.get("title"), cleaned.get("authors")
        if title and authors:
            # Compared in Python because SQLite has no idea that "П" and "п" are the same letter.
            same_authors = Book.objects.filter(authors__in=authors).exclude(pk=self.instance.pk).distinct()
            if any(t.casefold() == title.casefold() for t in same_authors.values_list("title", flat=True)):
                raise forms.ValidationError("Тази книга от същия автор вече е в каталога.")
        return cleaned


class ReviewForm(StyledFormMixin, forms.ModelForm):
    """Stars and text. The book title is shown locked, just so you know where you are."""

    book_title = forms.CharField(label="Книга", required=False)
    disabled_fields = ("book_title",)

    class Meta:
        model = Review
        fields = ("book_title", "rating", "title", "body")
        labels = {"rating": "Твоята оценка", "title": "Заглавие на отзива", "body": "Отзив"}
        widgets = {
            "rating": forms.RadioSelect(choices=[(n, "★" * n) for n in range(5, 0, -1)]),
            "title": forms.TextInput(attrs={"placeholder": "С едно изречение"}),
            "body": forms.Textarea(attrs={"rows": 5, "placeholder": "Какво ти хареса и какво не?"}),
        }
        error_messages = {
            "rating": {"required": "Избери оценка от 1 до 5 звезди."},
            "body": {"required": "Напиши поне няколко думи.", "min_length": "Отзивът трябва да е поне 10 символа."},
        }

    def __init__(self, *args, book=None, **kwargs):
        super().__init__(*args, **kwargs)
        book = book or getattr(self.instance, "book", None)
        self.fields["book_title"].initial = str(book) if book else ""

    def clean_body(self):
        body = self.cleaned_data["body"].strip()
        if body.isupper() and len(body) > 20:
            raise forms.ValidationError("Моля, не пиши само с главни букви.")
        return body


class ShelfItemForm(StyledFormMixin, forms.ModelForm):
    """One dropdown: want to read, reading, done."""

    class Meta:
        model = ShelfItem
        fields = ("status",)
        labels = {"status": "Къде е книгата на рафта ти?"}


class BookSearchForm(StyledFormMixin, forms.Form):
    """The GET form behind catalog search and sorting."""

    SORT_CHOICES = [
        ("title", "Заглавие (А–Я)"),
        ("-created_at", "Най-нови"),
        ("-average_rating", "Най-високо оценени"),
        ("-published_year", "Година ↓"),
        ("published_year", "Година ↑"),
    ]

    q = forms.CharField(required=False, max_length=100, widget=forms.TextInput(attrs={"placeholder": "Заглавие, автор или ISBN…"}))
    genre = forms.ModelChoiceField(queryset=Genre.objects.all(), required=False, empty_label="Всички жанрове", to_field_name="slug")
    sort = forms.ChoiceField(choices=SORT_CHOICES, required=False)
    available = forms.BooleanField(required=False, label="Само налични за заемане")
