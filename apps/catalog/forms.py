from django import forms
from .models import Book, Review


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ("title", "authors", "genres", "description", "isbn", "published_year", "cover")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Заглавие на книгата"}),
            "description": forms.Textarea(attrs={"rows": 5, "placeholder": "Кратко описание"}),
            "isbn": forms.TextInput(attrs={"placeholder": "ISBN, ако е наличен"}),
        }
        help_texts = {"cover": "Качи корица, за която имаш право да използваш."}


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ("rating", "title", "body")
        widgets = {
            "rating": forms.Select(choices=[(n, f"{n}/5") for n in range(1, 6)]),
            "title": forms.TextInput(attrs={"placeholder": "Заглавие на отзива"}),
            "body": forms.Textarea(attrs={"rows": 4, "placeholder": "Какво мислиш за книгата?"}),
        }

    def clean_body(self):
        body = self.cleaned_data["body"].strip()
        if len(body) < 10:
            raise forms.ValidationError("Отзивът трябва да съдържа поне 10 символа.")
        return body
