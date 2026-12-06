from django import forms
from .models import ReadingClub, Discussion


class ReadingClubForm(forms.ModelForm):
    class Meta:
        model = ReadingClub
        fields = ("name", "description", "is_private")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Име на клуба"}),
            "description": forms.Textarea(attrs={"rows": 5, "placeholder": "За какво е клубът?"}),
        }


class DiscussionForm(forms.ModelForm):
    class Meta:
        model = Discussion
        fields = ("title", "body")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Тема на дискусията"}),
            "body": forms.Textarea(attrs={"rows": 6, "placeholder": "Започни разговора..."}),
        }

    def clean_body(self):
        body = self.cleaned_data["body"].strip()
        if len(body) < 5:
            raise forms.ValidationError("Съобщението е твърде кратко.")
        return body
