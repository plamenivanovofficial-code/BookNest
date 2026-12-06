# BookNest

BookNest is a library community project for discovering books, maintaining a personal library, and coordinating book lending.

## Project status

This repository is under active development. Features described below are planned until implemented and tested.

## Planned applications

- `accounts` — user profiles and account-related functionality
- `catalog` — books, authors, genres, and book discovery
- `lending` — listings, loan requests, and lending workflows
- `community` — reading clubs, discussions, and reviews
- `notifications` — user notifications
- `api` — REST API endpoints and serializers

## Technology

- Python / Django
- PostgreSQL (Neon)
- Django REST Framework
- Render deployment

## Local setup

1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env`.
4. Add a new secret key and your Neon PostgreSQL connection URL to `.env`.
5. Configure Django settings to read the environment variables.
6. Run Django's system check: `python manage.py check`.

Do not commit `.env`. Do not paste database credentials or secret keys into issues, chat messages, or source control.

## Database

The intended database is PostgreSQL hosted by Neon. Configure the Django database settings to read `DATABASE_URL`. Do not run migrations until the database settings and user model decisions have been checked.

## Deployment

The `build.sh` script installs dependencies and collects static files. Configure the Render service with:

- Build command: `bash build.sh`
- Start command: `gunicorn config.wsgi:application`
- Environment variables: `SECRET_KEY`, `DEBUG=False`, `DATABASE_URL`, `ALLOWED_HOSTS`, and `CSRF_TRUSTED_ORIGINS`

Database migrations should be run as a deliberate deployment step after confirming the schema and settings. Do not silently run migrations on every web-service restart.

## Legal note on digital books

Only upload or distribute digital books that are public domain, licensed for redistribution, or explicitly authorized by the rights holder.

## Security checklist

- Keep `.env` out of Git.
- Use a newly generated `SECRET_KEY`.
- Rotate any database password that has been exposed.
- Set `DEBUG=False` in production.
- Restrict `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` to the actual deployment domain.
- Validate permissions on all lending, profile, and moderation actions.

## Development workflow

Make small, understandable changes. Run `python manage.py check` after configuration changes and add tests alongside each feature.
