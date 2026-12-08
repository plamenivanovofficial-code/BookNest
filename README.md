# BookNest

BookNest is a community platform for people who share physical books. Readers keep a personal shelf with a yearly reading goal, lend their books to readers in their city through a request → approve → return workflow, review books, and discuss them in reading clubs. Background jobs send notifications and due-date reminders and keep book ratings up to date.

**Live demo:** https://booknest-6ntc.onrender.com

Want to poke around without registering? Use one of the demo accounts (password for all of them: `BookNest-demo-2026`):

| Username | Role | Good for trying |
| --- | --- | --- |
| `maria` | Reader | Shelf, reviews, sending loan requests |
| `georgi` | Reader | Lending listings, approving requests |
| `elena` | Reader | Reading clubs and discussions |
| `nikolay` | Reader | Notifications |
| `librarian` | Librarian (moderator) | Editing the catalog, moderating any content |

The free Render instance falls asleep when idle, so the first page load can take up to a minute. Grab a coffee, it wakes up.

---

## Features

| Area | What it does |
| --- | --- |
| Public section | Home page, catalog with search / genre filter / sorting, top-rated ranking, authors, book details with reviews, lending listings, public reading clubs, public profiles, REST API |
| Private section | Dashboard, personal shelf with reading goal, create/edit/delete books, reviews, listings, clubs, discussions and comments, loan requests (send, cancel, approve, decline, mark returned), notifications, account settings, account deletion |
| Roles | **Readers** (default group for every new user) create content and manage only their own. **Librarians** (moderators) can edit the catalog and moderate any review, listing, club or discussion. Groups and permissions are created automatically after `migrate` |
| Background jobs | Celery + Redis: notifications with email, rating recalculation after each review, daily due-date reminders, weekly cleanup of old notifications, nightly rating safety net (Celery beat) |
| REST API | Django REST Framework ViewSets with a router, custom object-level permission, validation in serializers, throttling. The navbar bell polls the API for the unread count |

## Tech stack

- Python 3.13, Django 6.1, Django REST Framework 3.18
- PostgreSQL (Neon in production, any PostgreSQL locally; SQLite fallback for a quick look)
- Celery 5.7 with Redis as the broker
- WhiteNoise for static files, Gunicorn, Render for hosting
- Hand-written responsive CSS (no framework), vanilla JavaScript

## Project structure

```
config/            settings, URLs, Celery app, WSGI/ASGI
apps/
  core/            abstract models (TimeStampedModel, OwnedModel), validators, view mixins,
                   form mixin, template tags/filters, context processor, home/about views, seed_demo command
  accounts/        custom User (AbstractUser) + Profile (1:1), registration/login, dashboard,
                   settings, account deletion, groups & permissions (roles.py, setup_groups command)
  catalog/         Author, Genre, Book, Review, ShelfItem; catalog, top-rated, authors, shelf
  lending/         Listing, LoanRequest with a state machine (approve/decline/cancel/return)
  community/       ReadingClub, Discussion, Comment
  notifications/   Notification model, Celery tasks, notify() service
  api/             serializers, permissions, ViewSets, stats endpoint
templates/         base template, partials, 40+ page templates, 400/403/404/500 pages
static/            css/style.css, js/main.js, img/
```

### Data model

- One-to-one: `User` ↔ `Profile`
- Many-to-one: `Book.added_by`, `Review.book`, `Review.user`, `Listing.book`, `Listing.owner`, `LoanRequest.listing`, `LoanRequest.requester`, `Discussion.club`, `Comment.discussion`, `Notification.recipient`, `ReadingClub.current_book`, ...
- Many-to-many: `Book.authors`, `Book.genres`, `ReadingClub.members`, `User.favorite_genres`
- Database constraints: one review per user and book, rating between 1 and 5, unique non-empty ISBN, one pending request per user and listing, loan length between 1 and 60 days, one shelf entry per user and book

## Local setup

Requirements: Python 3.12+, PostgreSQL (optional: Redis).

```bash
git clone https://github.com/plamenivanovofficial-code/booknest.git
cd booknest
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
# optional: edit .env to set your own SECRET_KEY and a PostgreSQL DATABASE_URL
python manage.py migrate           # also creates the Readers and Librarians groups
python manage.py seed_demo         # optional demo data
python manage.py createsuperuser   # optional
python manage.py runserver
```

Open http://localhost:8000.

### Environment variables

| Variable | Required | Description |
| --- | --- | --- |
| `SECRET_KEY` | yes in production | Django secret key. Locally it falls back to a dev-only key, so the project starts without a `.env` |
| `DEBUG` | no | Defaults to `True` locally and `False` on Render |
| `DATABASE_URL` | no locally, yes in production | e.g. `postgresql://user:pass@localhost:5432/booknest`. If missing, `db.sqlite3` is used. The live site runs on PostgreSQL (Neon) |
| `ALLOWED_HOSTS` | no | Comma-separated hosts (default `localhost,127.0.0.1`). On Render the host is added automatically |
| `CSRF_TRUSTED_ORIGINS` | no | Comma-separated origins. On Render added automatically |
| `REDIS_URL` | no | Celery broker. Without it tasks run immediately in-process (handy for development) |
| `SITE_URL` | no | Absolute URL used in emails |
| `EMAIL_BACKEND`, `DEFAULT_FROM_EMAIL` | no | Console backend by default |
| `SERVE_MEDIA` | no | `True` lets Django serve uploaded files when `DEBUG=False` |
| `DEMO_PASSWORD` | no | Password for the demo users created by `seed_demo` |
| `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD` | no | Used by `start.sh` to create an admin on deploy |

A full sample is in [`.env.example`](.env.example).

### Running Celery locally

```bash
# with Redis running and REDIS_URL set in .env
celery -A config worker --beat --loglevel=info
```

### Tests

```bash
python manage.py test
```

51 tests cover the user model and groups, registration and profiles, validators and custom template tags, permissions on all CRUD views, the lending state machine, Celery tasks, notifications and the REST API.

## REST API

Browsable at `/api/`. Session or Basic authentication.

| Endpoint | Methods | Access |
| --- | --- | --- |
| `/api/books/?search=&genre=&ordering=rating` | GET | public |
| `/api/books/{id}/reviews/` | GET | public |
| `/api/genres/` | GET | public |
| `/api/reviews/` | GET, POST, PATCH, DELETE | read public, write authenticated, change owner or moderator |
| `/api/listings/?city=` | GET, POST, PATCH, DELETE | read public, write authenticated, change owner or moderator |
| `/api/notifications/`, `/api/notifications/unread_count/`, `/api/notifications/{id}/read/` | GET, POST | current user only |
| `/api/stats/` | GET | public |

## Deployment (Render + Neon)

1. Create a PostgreSQL database on [Neon](https://neon.tech) and copy its connection string.
2. On [Render](https://render.com) create a **Key Value** (Redis) instance and copy its internal URL.
3. Create a **Web Service** from this repository:
   - Build command: `bash build.sh`
   - Start command: `bash start.sh`
   - Environment: `SECRET_KEY`, `DEBUG=False`, `DATABASE_URL`, `REDIS_URL`, `SERVE_MEDIA=True`, `DEMO_PASSWORD`, `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD`, `PYTHON_VERSION=3.13.5`

`start.sh` applies migrations, syncs the groups, loads demo data once, creates the superuser and then runs the Celery worker (with beat) next to Gunicorn, because the free plan allows only one service. A [`render.yaml`](render.yaml) blueprint with the same setup is included.

Note: on the free plan the service sleeps after 15 minutes without traffic, and uploaded files are stored on the instance disk, which is reset on every deploy.

## Security

- CSRF protection on every form, POST-only state changes (approve, join club, mark read, logout)
- Object-level permission checks in views (`OwnerOrModeratorRequiredMixin`) and in the API (`IsOwnerOrModeratorOrReadOnly`); querysets are always scoped to the current user where needed, so changing an id in the URL returns 403/404
- ORM only, no raw SQL; templates auto-escape user content
- Disabled form fields cannot be changed by tampering with the request
- Redirects after notifications only to the same host
- Upload size limits, ISBN checksum validation, HTTPS-only cookies and HSTS when `DEBUG=False`
- Secrets only in environment variables

## A note on the commit history

The project was built in a short, intensive period, so the history consists of a few larger, logically grouped commits instead of daily ones.

## Legal note

Upload only covers you are allowed to use. BookNest is for lending physical books, not for sharing digital copies.
