from django.conf import settings
from django.db import models


class ReadingClub(models.Model):
    name = models.CharField(max_length=140)
    description = models.TextField(max_length=1500)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_reading_clubs")
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="reading_clubs", blank=True)
    is_private = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class Discussion(models.Model):
    club = models.ForeignKey(ReadingClub, on_delete=models.CASCADE, related_name="discussions")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="club_discussions")
    title = models.CharField(max_length=180)
    body = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.title
