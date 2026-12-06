"""Forms for sign up, login, profile and (hopefully never) deleting your account."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from apps.core.forms import StyledFormMixin

from .models import Profile

User = get_user_model()


class RegisterForm(StyledFormMixin, UserCreationForm):
    """Sign up: username, email (one account per email, no tricks) and the password twice."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")
        labels = {"username": "Потребителско име", "email": "Имейл"}
        help_texts = {"username": "До 150 символа: букви, цифри и @/./+/-/_ ."}
        widgets = {
            "username": forms.TextInput(attrs={"placeholder": "напр. ivan_reads", "autofocus": True}),
            "email": forms.EmailInput(attrs={"placeholder": "name@example.com"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].label = "Парола"
        self.fields["password2"].label = "Повтори паролата"
        self.fields["password1"].widget.attrs["placeholder"] = "Поне 8 символа"
        self.fields["password2"].widget.attrs["placeholder"] = "Същата парола"
        self.fields["email"].required = True

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Този имейл вече е регистриран.")
        return email


class LoginForm(StyledFormMixin, AuthenticationForm):
    """Login, with human error messages in Bulgarian instead of a dry "invalid login"."""

    error_messages = {
        "invalid_login": "Грешно потребителско име или парола.",
        "inactive": "Този профил е деактивиран.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Потребителско име"
        self.fields["password"].label = "Парола"
        self.fields["username"].widget.attrs["placeholder"] = "Твоето потребителско име"


class ProfileForm(StyledFormMixin, forms.ModelForm):
    """Edit your profile. Username and email are on display but locked, no touching them here."""

    username = forms.CharField(label="Потребителско име", required=False, help_text="Потребителското име не може да се променя.")
    email = forms.EmailField(label="Имейл", required=False)
    disabled_fields = ("username", "email")

    class Meta:
        model = Profile
        fields = ("username", "email", "display_name", "bio", "location", "avatar", "is_private")
        widgets = {
            "display_name": forms.TextInput(attrs={"placeholder": "Как да те наричаме?"}),
            "bio": forms.Textarea(attrs={"placeholder": "Любими автори, какво четеш в момента…", "rows": 4}),
            "location": forms.TextInput(attrs={"placeholder": "Град"}),
        }
        help_texts = {
            "is_private": "Ако е включено, профилът ти е видим само за теб и администраторите.",
            "avatar": "JPG или PNG до 2 MB.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].initial = self.instance.user.username
        self.fields["email"].initial = self.instance.user.email


class AccountSettingsForm(StyledFormMixin, forms.ModelForm):
    """Personal stuff, favorite genres and how many books you swear you will read this year."""

    class Meta:
        model = User
        fields = ("first_name", "last_name", "favorite_genres", "reading_goal")
        labels = {"first_name": "Име", "last_name": "Фамилия"}
        widgets = {"favorite_genres": forms.CheckboxSelectMultiple()}

    def clean_reading_goal(self):
        goal = self.cleaned_data["reading_goal"]
        if not 1 <= goal <= 365:
            raise forms.ValidationError("Целта трябва да е между 1 и 365 книги.")
        return goal


class AccountDeleteForm(forms.Form):
    """Type your username before we delete anything. One random click should not end your account."""

    confirm = forms.CharField(
        label="Напиши потребителското си име, за да потвърдиш",
        widget=forms.TextInput(attrs={"autocomplete": "off", "class": "input"}),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_confirm(self):
        value = self.cleaned_data["confirm"]
        if value != self.user.username:
            raise forms.ValidationError("Потребителското име не съвпада.")
        return value
