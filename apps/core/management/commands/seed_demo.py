"""Fills an empty database with demo content so the site can be explored right away.

Usage: python manage.py seed_demo [--password DEMO_PASSWORD]
"""

import os
import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.accounts.roles import LIBRARIANS_GROUP, sync_groups
from apps.catalog.models import Author, Book, Genre, Review, ShelfItem
from apps.community.models import Comment, Discussion, ReadingClub
from apps.lending.models import Listing, LoanRequest

GENRES = ["Класика", "Роман", "Фантастика", "Поезия", "Приключения", "Криминале", "Исторически", "Детски"]

BOOKS = [
    ("Под игото", ["Иван Вазов"], ["Класика", "Исторически"], 1894, 480, "Романът за живота в българско градче в навечерието на Априлското въстание."),
    ("Бай Ганьо", ["Алеко Константинов"], ["Класика"], 1895, 180, "Невероятни разкази за един съвременен българин."),
    ("Тютюн", ["Димитър Димов"], ["Роман", "Исторически"], 1951, 760, "Сага за амбицията, любовта и тютюневата индустрия."),
    ("Железният светилник", ["Димитър Талев"], ["Роман", "Исторически"], 1952, 520, "Първата част от тетралогията за рода Глаушеви."),
    ("Гераците", ["Елин Пелин"], ["Класика"], 1911, 120, "Повест за разпада на един патриархален род."),
    ("Престъпление и наказание", ["Фьодор Достоевски"], ["Класика", "Роман"], 1866, 640, "Разколников и цената на една идея."),
    ("Гордост и предразсъдъци", ["Джейн Остин"], ["Класика", "Роман"], 1813, 430, "Елизабет Бенет и господин Дарси."),
    ("Пътешествие до центъра на Земята", ["Жул Верн"], ["Приключения", "Фантастика"], 1864, 300, "Експедиция през вулкан към недрата на планетата."),
    ("Машината на времето", ["Хърбърт Уелс"], ["Фантастика"], 1895, 140, "Пътешественик във времето вижда далечното бъдеще."),
    ("Шерлок Холмс: Баскервилското куче", ["Артър Конан Дойл"], ["Криминале"], 1902, 250, "Проклятието над рода Баскервил."),
    ("Островът на съкровищата", ["Робърт Луис Стивънсън"], ["Приключения", "Детски"], 1883, 290, "Джим Хокинс и картата на капитан Флинт."),
    ("Стихотворения", ["Христо Ботев"], ["Поезия", "Класика"], 1875, 90, "Цялото поетично наследство на Ботев."),
]

CITIES = ["София", "Пловдив", "Варна", "Бургас", "Русе", "Велико Търново"]


class Command(BaseCommand):
    """Adds demo data only if the catalog is empty, so it is safe to run on every deploy."""

    help = "Creates demo users, books, listings, reviews and reading clubs."

    def add_arguments(self, parser):
        parser.add_argument("--password", default=os.environ.get("DEMO_PASSWORD", "BookNest-demo-2026"))

    @transaction.atomic
    def handle(self, *args, password, **options):
        if Book.objects.exists():
            self.stdout.write(self.style.WARNING("Database already has books, nothing to do."))
            return
        random.seed(7)
        sync_groups()
        User = get_user_model()

        def make_user(username, **extra):
            user, created = User.objects.get_or_create(
                username=username, defaults={"email": f"{username}@booknest.example", **extra}
            )
            if created:
                user.set_password(password)
                user.save()
            return user

        readers = [make_user(name) for name in ("maria", "georgi", "elena", "nikolay")]
        librarian = make_user("librarian", is_staff=True)
        librarian.groups.add(Group.objects.get(name=LIBRARIANS_GROUP))
        for user, city in zip(readers + [librarian], CITIES):
            user.profile.location = city
            user.profile.display_name = user.username.capitalize()
            user.profile.bio = "Чета всичко, което ми попадне. Обичам да обменям книги."
            user.profile.save()

        genres = {name: Genre.objects.create(name=name, slug=slugify(name, allow_unicode=True) or f"g{i}") for i, name in enumerate(GENRES)}
        for user in readers:
            user.favorite_genres.set(random.sample(list(genres.values()), 3))

        books = []
        for title, authors, genre_names, year, pages, description in BOOKS:
            book = Book.objects.create(
                title=title, published_year=year, pages=pages, description=description, added_by=random.choice(readers)
            )
            book.authors.set([Author.objects.get_or_create(name=a)[0] for a in authors])
            book.genres.set([genres[g] for g in genre_names])
            books.append(book)

        texts = [
            "Прочетох я на един дъх, героите са изключително живи.",
            "Класика, към която се връщам отново и отново. Препоръчвам!",
            "Малко бавно начало, но финалът си заслужава.",
            "Езикът е великолепен, всяка страница е удоволствие.",
        ]
        for book in books:
            for user in random.sample(readers, random.randint(1, 3)):
                Review.objects.create(book=book, user=user, rating=random.randint(3, 5), title="Впечатления", body=random.choice(texts))
            book.recalculate_rating()

        for user in readers:
            for book, status in zip(random.sample(books, 4), ["read", "read", "reading", "want"]):
                ShelfItem.objects.create(user=user, book=book, status=status)

        listings = []
        for i, book in enumerate(books[:9]):
            owner = readers[i % len(readers)]
            listings.append(
                Listing.objects.create(
                    book=book, owner=owner, city=owner.profile.location, max_days=random.choice([14, 21, 30]),
                    condition=random.choice(Listing.Condition.values), description="Предаване на ръка или с куриер.",
                )
            )
        LoanRequest.objects.create(listing=listings[0], requester=readers[1], message="Здравей! Може ли за 2 седмици?")
        approved = LoanRequest.objects.create(listing=listings[1], requester=readers[2], message="Ще я пазя!")
        approved.approve()
        LoanRequest.objects.filter(pk=approved.pk).update(due_date=timezone.localdate() + timedelta(days=1))

        clubs = [
            ("Класиците в неделя", "Всяка неделя обсъждаме по една класика от българската и световната литература.", books[0]),
            ("Фантастичните четвъртъци", "За фенове на научната фантастика, от Жул Верн до днес.", books[8]),
            ("Криминални умове", "Разплитаме загадки заедно.", books[9]),
        ]
        for (name, description, current), founder in zip(clubs, readers):
            club = ReadingClub.objects.create(name=name, description=description, created_by=founder, current_book=current)
            club.members.add(founder, *random.sample([r for r in readers if r != founder], 2))
            discussion = Discussion.objects.create(
                club=club, author=founder, title=f"Какво мислите за „{current.title}“?",
                body="Споделете първите си впечатления. Без спойлери след трета глава!", is_pinned=True,
            )
            for member in club.members.exclude(pk=founder.pk):
                Comment.objects.create(discussion=discussion, author=member, body="Много ми хареса началото, нямам търпение за следващата среща.")

        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready: {len(books)} books, {len(listings)} listings, {len(clubs)} clubs. "
            f"Users: maria, georgi, elena, nikolay, librarian (password: {password})"
        ))
