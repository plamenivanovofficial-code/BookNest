from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import Profile

User = get_user_model()


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Email", widget=forms.EmailInput(attrs={"placeholder": "name@example.com"}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Този имейл вече е регистриран.")
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("display_name", "bio", "location", "avatar", "is_private")
        widgets = {
            "display_name": forms.TextInput(attrs={"placeholder": "Име за показване"}),
            "bio": forms.Textarea(attrs={"placeholder": "Няколко думи за теб", "rows": 4}),
            "location": forms.TextInput(attrs={"placeholder": "Град"}),
        }
        help_texts = {"is_private": "Ако е включено, профилът ти е видим само за теб и администраторите."}
