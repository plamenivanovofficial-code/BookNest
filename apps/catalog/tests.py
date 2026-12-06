from django.core.exceptions import ValidationError
from django.template import Context, Template
from django.test import TestCase
from django.urls import reverse

from apps.catalog.forms import BookForm
from apps.catalog.models import Review, ShelfItem
from apps.core.templatetags.booknest_tags import bg_plural, initials, stars
from apps.core.testing import make_book, make_user
from apps.core.validators import ISBNValidator


class ValidatorTests(TestCase):
    def test_isbn_validator_accepts_valid_isbn10_and_isbn13(self):
        validator = ISBNValidator()
        validator("0-306-40615-2")
        validator("978-0-306-40615-7")

    def test_isbn_validator_rejects_wrong_check_digit(self):
        with self.assertRaises(ValidationError):
            ISBNValidator()("978-0-306-40615-8")

    def test_future_published_year_is_invalid(self):
        book = make_book()
        book.published_year = 3000
        with self.assertRaises(ValidationError):
            book.full_clean()


class TemplateTagTests(TestCase):
    def test_stars_filter(self):
        self.assertEqual(stars(3.6), "★★★★☆")
        self.assertEqual(stars(None), "☆☆☆☆☆")

    def test_initials_and_plural_filters(self):
        self.assertEqual(initials("Иван Вазов"), "ИВ")
        self.assertEqual(bg_plural(1, "книга,книги"), "книга")
        self.assertEqual(bg_plural(5, "книга,книги"), "книги")

    def test_status_badge_tag_escapes_and_renders(self):
        book = make_book()
        from apps.core.testing import make_listing

        listing = make_listing(book, make_user())
        html = Template("{% load booknest_tags %}{% status_badge listing %}").render(Context({"listing": listing}))
        self.assertIn('class="badge badge-available"', html)


class BookViewTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner")
        self.other = make_user("other")
        self.book = make_book(added_by=self.owner, genre="Класика")

    def test_catalog_is_public_and_filters_by_genre(self):
        make_book("Друга книга", "Друг автор")
        response = self.client.get(reverse("catalog:book_list"), {"genre": "класика"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["books"]), [self.book])

    def test_search_by_author(self):
        response = self.client.get(reverse("catalog:book_list"), {"q": "Вазов"})
        self.assertContains(response, "Под игото")

    def test_non_owner_cannot_edit_book(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("catalog:book_update", args=[self.book.pk])).status_code, 403)

    def test_librarian_can_edit_any_book(self):
        from django.contrib.auth.models import Group

        librarian = make_user("lib")
        librarian.groups.add(Group.objects.get(name="Librarians"))
        self.client.force_login(librarian)
        self.assertEqual(self.client.get(reverse("catalog:book_update", args=[self.book.pk])).status_code, 200)

    def test_owner_delete_requires_confirmation_post(self):
        self.client.force_login(self.owner)
        url = reverse("catalog:book_delete", args=[self.book.pk])
        self.assertContains(self.client.get(url), "Да, изтрий")
        self.assertRedirects(self.client.post(url), reverse("catalog:book_list"))

    def test_duplicate_book_form_error(self):
        author = self.book.authors.first()
        form = BookForm(data={"title": "под  игото", "authors": [author.pk]})
        self.assertFalse(form.is_valid())
        self.assertIn("вече е в каталога", str(form.non_field_errors()))


class ReviewTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.book = make_book(added_by=make_user("owner"))
        self.client.force_login(self.user)

    def test_review_updates_average_rating_in_background_task(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("catalog:review_create", args=[self.book.pk]), {"rating": 4, "body": "Чудесна книга, препоръчвам."})
        self.book.refresh_from_db()
        self.assertEqual(self.book.reviews_count, 1)
        self.assertEqual(float(self.book.average_rating), 4.0)

    def test_review_notifies_book_owner(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("catalog:review_create", args=[self.book.pk]), {"rating": 5, "body": "Невероятна история!"})
        self.assertTrue(self.book.added_by.notifications.filter(title__icontains="отзив").exists())

    def test_second_review_redirects_to_edit(self):
        review = Review.objects.create(book=self.book, user=self.user, rating=3, body="Достатъчно дълъг текст.")
        response = self.client.get(reverse("catalog:review_create", args=[self.book.pk]))
        self.assertRedirects(response, reverse("catalog:review_update", args=[review.pk]))

    def test_short_review_shows_custom_error(self):
        response = self.client.post(reverse("catalog:review_create", args=[self.book.pk]), {"rating": 4, "body": "кратко"})
        self.assertContains(response, "поне 10 символа")


class ShelfTests(TestCase):
    def test_marking_book_as_read_sets_finish_date(self):
        user = make_user()
        book = make_book()
        self.client.force_login(user)
        self.client.post(reverse("catalog:shelf_update", args=[book.pk]), {"status": "read"})
        item = ShelfItem.objects.get(user=user, book=book)
        self.assertIsNotNone(item.finished_on)
        self.client.post(reverse("catalog:shelf_update", args=[book.pk]), {"status": "reading"})
        item.refresh_from_db()
        self.assertIsNone(item.finished_on)
