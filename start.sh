#!/usr/bin/env bash
# Render start command. The free plan has a single web service, so the Celery
# worker (with the beat scheduler embedded) runs next to gunicorn in the same container.
set -o errexit

python manage.py migrate --noinput
python manage.py setup_groups
python manage.py seed_demo
if [ -n "$DJANGO_SUPERUSER_USERNAME" ]; then
  python manage.py createsuperuser --noinput || true
fi

if [ -n "$REDIS_URL" ]; then
  # The --without-* flags cut chatter with Redis, so the free Upstash quota does not cry.
  celery -A config worker --beat --loglevel=info --concurrency=1 --without-gossip --without-mingle --without-heartbeat &
fi

exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 60
