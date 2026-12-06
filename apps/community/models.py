"""Reading clubs with members, topics and comments."""

from django.conf import settings
from django.core.validators import MinLengthValidator
from django.db import models
from django.urls import reverse

from apps.core.models import OwnedModel, TimeStampedModel


class ReadingClub(OwnedModel, TimeStampedModel):
    """A club of readers. Private ones are visible only to their members."""

    owner_field = "created_by"

    name = models.CharField(max_length=140, unique=True, validators=[MinLengthValidator(3)], verbose_name="Име")
    description = models.TextField(max_length=1500, verbose_name="Описание")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_reading_clubs")
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="reading_clubs", blank=True)
    current_book = models.ForeignKey(
        "catalog.Book", on_delete=models.SET_NULL, null=True, blank=True, related_name="clubs_reading",
        verbose_name="Книга на месеца",
    )
    is_private = models.BooleanField(default=False, verbose_name="Частен клуб")

    class Meta:
        ordering = ("name",)
        verbose_name = "читателски клуб"
        verbose_name_plural = "читателски клубове"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("community:club_detail", kwargs={"pk": self.pk})

    def has_member(self, user):
        return user.is_authenticated and (self.created_by_id == user.pk or self.members.filter(pk=user.pk).exists())

    def is_visible_to(self, user):
        return not self.is_private or self.has_member(user) or (user.is_authenticated and user.is_staff)


class Discussion(OwnedModel, TimeStampedModel):
    """A topic in a club. Pinned ones float to the top."""

    owner_field = "author"

    club = models.ForeignKey(ReadingClub, on_delete=models.CASCADE, related_name="discussions")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="club_discussions")
    title = models.CharField(max_length=180, validators=[MinLengthValidator(4)], verbose_name="Тема")
    body = models.TextField(max_length=5000, validators=[MinLengthValidator(5)], verbose_name="Текст")
    is_pinned = models.BooleanField(default=False, verbose_name="Закачена")

    class Meta:
        ordering = ("-is_pinned", "-created_at")
        verbose_name = "дискусия"
        verbose_name_plural = "дискусии"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("community:discussion_detail", kwargs={"pk": self.pk})


class Comment(OwnedModel, TimeStampedModel):
    """A reply in a topic."""

    owner_field = "author"

    discussion = models.ForeignKey(Discussion, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="discussion_comments")
    body = models.TextField(max_length=2000, validators=[MinLengthValidator(2)], verbose_name="Коментар")

    class Meta:
        ordering = ("created_at",)
        verbose_name = "коментар"
        verbose_name_plural = "коментари"

    def __str__(self):
        return f"{self.author}: {self.body[:40]}"
