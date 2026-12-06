from django.test import TestCase
from django.urls import reverse

from apps.community.models import Comment, ReadingClub
from apps.core.testing import make_user


class ClubTests(TestCase):
    def setUp(self):
        self.founder = make_user("founder")
        self.club = ReadingClub.objects.create(name="Нощни читатели", description="Четем нощем.", created_by=self.founder)
        self.club.members.add(self.founder)
        self.private = ReadingClub.objects.create(name="Тайният клуб", description="Само с покана.", created_by=self.founder, is_private=True)

    def test_private_clubs_hidden_from_anonymous(self):
        response = self.client.get(reverse("community:club_list"))
        self.assertContains(response, "Нощни читатели")
        self.assertNotContains(response, "Тайният клуб")
        self.assertEqual(self.client.get(self.private.get_absolute_url()).status_code, 404)

    def test_join_and_leave_club(self):
        user = make_user()
        self.client.force_login(user)
        url = reverse("community:club_membership", args=[self.club.pk])
        self.client.post(url)
        self.assertTrue(self.club.members.filter(pk=user.pk).exists())
        self.client.post(url)
        self.assertFalse(self.club.members.filter(pk=user.pk).exists())

    def test_non_member_cannot_start_discussion(self):
        self.client.force_login(make_user())
        response = self.client.get(reverse("community:discussion_create", args=[self.club.pk]))
        self.assertEqual(response.status_code, 403)

    def test_comment_notifies_discussion_author(self):
        member = make_user("member")
        self.club.members.add(member)
        discussion = self.club.discussions.create(author=self.founder, title="Първа тема", body="Какво четете?")
        self.client.force_login(member)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(discussion.get_absolute_url(), {"body": "Чета Талев."})
        self.assertEqual(Comment.objects.count(), 1)
        self.assertTrue(self.founder.notifications.filter(title="Нов коментар").exists())

    def test_only_founder_can_delete_club(self):
        member = make_user("member")
        self.club.members.add(member)
        self.client.force_login(member)
        self.assertEqual(self.client.post(reverse("community:club_delete", args=[self.club.pk])).status_code, 403)
