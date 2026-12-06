from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.notifications.services import notify

from .models import LoanRequest

STATUS_MESSAGES = {
    LoanRequest.Status.APPROVED: ("Заявката ти е одобрена", "{owner} одобри заявката ти за „{book}“. Върни я до {due}."),
    LoanRequest.Status.DECLINED: ("Заявката ти е отказана", "{owner} не може да ти заеме „{book}“ този път."),
}


@receiver(post_save, sender=LoanRequest)
def notify_about_loan_request(sender, instance, created, update_fields=None, **kwargs):
    listing = instance.listing
    if created:
        notify(
            listing.owner,
            "Нова заявка за заемане",
            f"{instance.requester.username} иска да заеме „{listing.book}“.",
            url="/lending/incoming/",
            kind="loan",
        )
        return
    if update_fields and "status" in update_fields and instance.status in STATUS_MESSAGES:
        title, template = STATUS_MESSAGES[instance.status]
        due = instance.due_date.strftime("%d.%m.%Y") if instance.due_date else "-"
        notify(
            instance.requester,
            title,
            template.format(owner=listing.owner.username, book=listing.book, due=due),
            url="/lending/my-requests/",
            kind="loan",
        )
