#!/usr/bin/env bash
set -o errexit

python manage.py migrate --noinput
python manage.py seed_examples

# Create the admin account if its variables are set and it does not exist yet.
if [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
    python manage.py createsuperuser --noinput || echo "Superuser was not created (it may already exist)."
fi

exec gunicorn base.wsgi:application
