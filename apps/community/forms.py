"""Community forms."""

from django import forms

from apps.core.forms import StyledFormMixin

from .models import Comment, Discussion, ReadingClub


class ReadingClubForm(StyledFormMixin, forms.ModelForm):
    """Create or edit a club. Names are unique and "admin" is taken, nobody gets to play boss."""

    class Meta:
        model = ReadingClub
        fields = ("name", "description", "current_book", "is_private")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "напр. Нощни читатели"}),
            "description": forms.Textarea(attrs={"rows": 5, "placeholder": "Какво четете, колко често се събирате?"}),
        }
        help_texts = {"is_private": "Частните клубове се виждат само от членовете им."}
        error_messages = {"name": {"unique": "Клуб с това име вече съществува."}}

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        if name.lower() in {"admin", "booknest"}:
            raise forms.ValidationError("Това име е запазено.")
        return name


class DiscussionForm(StyledFormMixin, forms.ModelForm):
    """New topic. The club name is shown locked so you know where you are posting."""

    club_name = forms.CharField(label="Клуб", required=False)
    disabled_fields = ("club_name",)

    class Meta:
        model = Discussion
        fields = ("club_name", "title", "body")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Тема на дискусията"}),
            "body": forms.Textarea(attrs={"rows": 6, "placeholder": "Започни разговора..."}),
        }
        error_messages = {"title": {"min_length": "Темата е твърде кратка."}, "body": {"min_length": "Съобщението е твърде кратко."}}

    def __init__(self, *args, club=None, **kwargs):
        super().__init__(*args, **kwargs)
        club = club or getattr(self.instance, "club", None)
        self.fields["club_name"].initial = club.name if club else ""


class CommentForm(StyledFormMixin, forms.ModelForm):
    """One box for a comment. That's it."""

    class Meta:
        model = Comment
        fields = ("body",)
        labels = {"body": ""}
        widgets = {"body": forms.Textarea(attrs={"rows": 3, "placeholder": "Напиши коментар..."})}
