"""Our own User (extends the built-in one) and the public reader profile."""

from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse

from apps.core.validators import MaxFileSizeValidator


class User(AbstractUser):
    """Django's user, upgraded: unique email, favorite genres and a yearly reading goal."""

    email = models.EmailField(
        unique=True,
        verbose_name="Имейл",
        error_messages={"unique": "Потребител с този имейл вече съществува."},
    )
    favorite_genres = models.ManyToManyField(
        "catalog.Genre",
        related_name="fans",
        blank=True,
        verbose_name="Любими жанрове",
    )
    reading_goal = models.PositiveSmallIntegerField(
        default=12,
        verbose_name="Цел за годината (книги)",
        help_text="Колко книги искаш да прочетеш тази година.",
    )

    class Meta(AbstractUser.Meta):
        ordering = ("username",)

    @property
    def display_name(self):
        profile = getattr(self, "profile", None)
        if profile and profile.display_name:
            return profile.display_name
        return self.get_full_name() or self.username

    @property
    def is_librarian(self):
        return self.groups.filter(name="Librarians").exists()


class Profile(models.Model):
    """The reader's public business card. One-to-one with User, everybody gets exactly one."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField(max_length=80, blank=True, verbose_name="Име за показване")
    bio = models.TextField(max_length=500, blank=True, verbose_name="За мен")
    location = models.CharField(
        max_length=120,
        blank=True,
        verbose_name="Град",
        validators=[RegexValidator(r"^[^\d<>]*$", "Градът не може да съдържа цифри или специални знаци.")],
    )
    avatar = models.ImageField(
        upload_to="profiles/",
        blank=True,
        null=True,
        verbose_name="Аватар",
        validators=[MaxFileSizeValidator(2)],
    )
    is_private = models.BooleanField(default=False, verbose_name="Частен профил")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("user__username",)

    def __str__(self):
        return self.display_name or self.user.get_username()

    def get_absolute_url(self):
        return reverse("accounts:profile", kwargs={"pk": self.pk})

    def is_visible_to(self, user):
        if not self.is_private:
            return True
        return bool(user.is_authenticated and (user.pk == self.user_id or user.is_staff))
