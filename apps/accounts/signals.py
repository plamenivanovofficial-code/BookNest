from django.conf import settings
from django.contrib.auth.models import Group
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile
from .roles import READERS_GROUP


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile_and_assign_group(sender, instance, created, **kwargs):
    """Every newcomer gets a profile and lands in the Readers group. Welcome aboard."""
    if not created:
        return
    Profile.objects.get_or_create(user=instance)
    group = Group.objects.filter(name=READERS_GROUP).first()
    if group:
        instance.groups.add(group)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def send_welcome_notification(sender, instance, created, **kwargs):
    if created:
        from apps.notifications.services import notify

        notify(
            instance,
            "Добре дошъл в BookNest!",
            "Добави книги на рафта си, предложи книга за заемане или се присъедини към клуб.",
            url="/accounts/dashboard/",
        )
