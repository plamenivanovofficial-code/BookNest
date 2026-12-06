from rest_framework import status
from rest_framework.test import APITestCase

from apps.catalog.models import Review
from apps.core.testing import make_book, make_listing, make_user


class ApiTests(APITestCase):
    def setUp(self):
        self.user = make_user()
        self.book = make_book()

    def test_books_are_public(self):
        response = self.client.get("/api/books/", {"search": "игото"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"][0]["title"], "Под игото")

    def test_anonymous_cannot_create_review(self):
        response = self.client.post("/api/reviews/", {"book": self.book.pk, "rating": 5, "body": "Супер книга е!"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_authenticated_review_create_and_owner_only_update(self):
        self.client.force_authenticate(self.user)
        response = self.client.post("/api/reviews/", {"book": self.book.pk, "rating": 5, "body": "Супер книга е!"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        review_id = response.data["id"]
        self.client.force_authenticate(make_user("intruder"))
        response = self.client.patch(f"/api/reviews/{review_id}/", {"rating": 1})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Review.objects.get(pk=review_id).rating, 5)

    def test_listing_owner_is_taken_from_request(self):
        self.client.force_authenticate(self.user)
        response = self.client.post("/api/listings/", {"book": self.book.pk, "city": "Варна", "max_days": 10, "status": "closed"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["owner"], "reader")
        self.assertEqual(response.data["status"], "available")

    def test_notifications_endpoint_returns_only_own(self):
        from apps.notifications.models import Notification

        Notification.objects.create(recipient=self.user, title="мое", message="m")
        Notification.objects.create(recipient=make_user("x"), title="чуждо", message="m")
        self.client.force_authenticate(self.user)
        response = self.client.get("/api/notifications/unread_count/")
        self.assertEqual(response.data, {"unread": 1})

    def test_stats_endpoint(self):
        make_listing(self.book, self.user)
        response = self.client.get("/api/stats/")
        self.assertEqual(response.data["books"], 1)
        self.assertEqual(response.data["available_listings"], 1)
