from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.core.testing import make_book, make_listing, make_user
from apps.lending.models import InvalidTransition, Listing, LoanRequest
from apps.notifications.tasks import send_due_date_reminders


class LoanWorkflowTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner")
        self.borrower = make_user("borrower")
        self.listing = make_listing(make_book(), self.owner, max_days=14)

    def request_book(self, **data):
        self.client.force_login(self.borrower)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse("lending:loan_request_create", args=[self.listing.pk]), data)

    def test_request_creates_loan_and_notifies_owner(self):
        response = self.request_book(message="Здравей!")
        self.assertRedirects(response, reverse("lending:my_requests"))
        self.assertEqual(LoanRequest.objects.get().status, LoanRequest.Status.PENDING)
        self.assertTrue(self.owner.notifications.filter(kind="loan").exists())

    def test_owner_cannot_request_own_listing(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("lending:loan_request_create", args=[self.listing.pk]))
        self.assertRedirects(response, self.listing.get_absolute_url())

    def test_due_date_beyond_listing_limit_is_rejected(self):
        too_late = timezone.localdate() + timedelta(days=30)
        response = self.request_book(due_date=too_late.isoformat())
        self.assertContains(response, "най-много 14 дни")
        self.assertFalse(LoanRequest.objects.exists())

    def test_approve_reserves_listing_and_declines_others(self):
        other = LoanRequest.objects.create(listing=self.listing, requester=make_user("third"))
        loan = LoanRequest.objects.create(listing=self.listing, requester=self.borrower)
        self.client.force_login(self.owner)
        self.client.post(reverse("lending:loan_request_action", args=[loan.pk, "approve"]))
        loan.refresh_from_db(); other.refresh_from_db(); self.listing.refresh_from_db()
        self.assertEqual(loan.status, LoanRequest.Status.APPROVED)
        self.assertEqual(loan.due_date, timezone.localdate() + timedelta(days=14))
        self.assertEqual(other.status, LoanRequest.Status.DECLINED)
        self.assertEqual(self.listing.status, Listing.Status.RESERVED)

    def test_borrower_cannot_approve_own_request(self):
        loan = LoanRequest.objects.create(listing=self.listing, requester=self.borrower)
        self.client.force_login(self.borrower)
        response = self.client.post(reverse("lending:loan_request_action", args=[loan.pk, "approve"]))
        self.assertEqual(response.status_code, 403)

    def test_invalid_transition_raises(self):
        loan = LoanRequest.objects.create(listing=self.listing, requester=self.borrower)
        with self.assertRaises(InvalidTransition):
            loan.mark_returned()

    def test_return_makes_listing_available_again(self):
        loan = LoanRequest.objects.create(listing=self.listing, requester=self.borrower)
        loan.approve()
        loan.mark_returned()
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.status, Listing.Status.AVAILABLE)

    def test_due_date_reminder_task_runs_once_per_loan(self):
        loan = LoanRequest.objects.create(listing=self.listing, requester=self.borrower)
        loan.approve()
        LoanRequest.objects.filter(pk=loan.pk).update(due_date=timezone.localdate() + timedelta(days=1))
        self.assertEqual(send_due_date_reminders(), 1)
        self.assertEqual(send_due_date_reminders(), 0)
        self.assertTrue(self.borrower.notifications.filter(kind="reminder").exists())


class ListingFormTests(TestCase):
    def test_book_field_is_disabled_when_editing(self):
        owner = make_user()
        listing = make_listing(make_book(), owner)
        self.client.force_login(owner)
        response = self.client.get(reverse("lending:listing_update", args=[listing.pk]))
        self.assertTrue(response.context["form"].fields["book"].disabled)

    def test_anonymous_user_redirected_to_login_on_create(self):
        response = self.client.get(reverse("lending:listing_create"))
        self.assertEqual(response.status_code, 302)
