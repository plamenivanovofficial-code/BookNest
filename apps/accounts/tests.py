from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from apps.accounts.forms import ProfileForm, RegisterForm
from apps.accounts.roles import LIBRARIANS_GROUP, READERS_GROUP
from apps.core.testing import PASSWORD, make_user


class UserModelTests(TestCase):
    def test_new_user_gets_profile_and_readers_group(self):
        user = make_user()
        self.assertIsNotNone(user.profile)
        self.assertTrue(user.groups.filter(name=READERS_GROUP).exists())

    def test_groups_have_distinct_permissions(self):
        readers = set(Group.objects.get(name=READERS_GROUP).permissions.values_list("codename", flat=True))
        librarians = set(Group.objects.get(name=LIBRARIANS_GROUP).permissions.values_list("codename", flat=True))
        self.assertIn("delete_review", librarians)
        self.assertNotIn("delete_review", readers)

    def test_display_name_prefers_profile_name(self):
        user = make_user()
        user.profile.display_name = "Мария"
        user.profile.save()
        self.assertEqual(user.display_name, "Мария")


class RegistrationTests(TestCase):
    def test_register_logs_user_in_and_redirects_to_dashboard(self):
        response = self.client.post(reverse("accounts:register"), {
            "username": "newbie", "email": "NEW@example.com", "password1": PASSWORD, "password2": PASSWORD,
        })
        self.assertRedirects(response, reverse("accounts:dashboard"))
        user = get_user_model().objects.get(username="newbie")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertEqual(user.email, "new@example.com")

    def test_duplicate_email_is_rejected_case_insensitively(self):
        make_user("first")
        form = RegisterForm(data={"username": "second", "email": "FIRST@example.com", "password1": PASSWORD, "password2": PASSWORD})
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_logged_in_user_is_redirected_away_from_login(self):
        self.client.force_login(make_user())
        self.assertRedirects(self.client.get(reverse("accounts:login")), reverse("accounts:dashboard"))


class ProfileTests(TestCase):
    def test_private_profile_hidden_from_others(self):
        owner = make_user("owner")
        owner.profile.is_private = True
        owner.profile.save()
        self.client.force_login(make_user("stranger"))
        self.assertEqual(self.client.get(reverse("accounts:profile", args=[owner.profile.pk])).status_code, 404)

    def test_profile_form_username_is_read_only(self):
        user = make_user()
        form = ProfileForm(data={"username": "hacker", "display_name": "X"}, instance=user.profile)
        self.assertTrue(form.fields["username"].disabled)
        self.assertTrue(form.is_valid())
        form.save()
        user.refresh_from_db()
        self.assertEqual(user.username, "reader")

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("accounts:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_account_delete_needs_matching_username(self):
        user = make_user()
        self.client.force_login(user)
        self.client.post(reverse("accounts:delete"), {"confirm": "wrong"})
        self.assertTrue(type(user).objects.filter(pk=user.pk).exists())
        self.client.post(reverse("accounts:delete"), {"confirm": "reader"})
        self.assertFalse(type(user).objects.filter(pk=user.pk).exists())
