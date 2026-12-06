from django import forms
from .models import Listing, LoanRequest


class ListingForm(forms.ModelForm):
    class Meta:
        model = Listing
        fields = ("book", "description", "condition", "city")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "Условия за заемане"}),
            "city": forms.TextInput(attrs={"placeholder": "Град"}),
        }


class LoanRequestForm(forms.ModelForm):
    class Meta:
        model = LoanRequest
        fields = ("message",)
        widgets = {"message": forms.Textarea(attrs={"rows": 3, "placeholder": "Кратко представяне и срок за заемане"})}
