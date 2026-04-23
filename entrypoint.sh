#!/bin/bash
set -e

# Security: Fail if SECRET_KEY is not set or is the insecure default
if [ -z "$DJANGO_SECRET_KEY" ] || [ "$DJANGO_SECRET_KEY" = "django-insecure-change-me-in-production" ] || [ "$DJANGO_SECRET_KEY" = "django-insecure-standby-dashboard-dev-key" ]; then
    echo "ERROR: DJANGO_SECRET_KEY must be set to a secure value (50+ random characters)."
    echo "Generate one with: python -c 'import secrets; print(secrets.token_urlsafe(50))'"
    exit 1
fi

# Security: Fail if superuser password is the default
if [ ! -z "$DJANGO_SUPERUSER_PASSWORD" ] && [ "$DJANGO_SUPERUSER_PASSWORD" = "admin123" ]; then
    echo "WARNING: Default superuser password detected. Set DJANGO_SUPERUSER_PASSWORD to a secure value."
fi

# Run migrations (idempotent - safe to run on every start)
echo "Running database migrations..."
python manage.py migrate --noinput

# Create superuser if environment variables provided and no users exist
if [ ! -z "$DJANGO_SUPERUSER_USERNAME" ] && [ ! -z "$DJANGO_SUPERUSER_PASSWORD" ]; then
    echo "Checking for existing superuser..."
    python -c '
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "standby_site.settings")
import django
django.setup()
from django.contrib.auth import get_user_model
User = get_user_model()
username = os.getenv("DJANGO_SUPERUSER_USERNAME")
if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(
        username=username,
        email=os.getenv("DJANGO_SUPERUSER_EMAIL", ""),
        password=os.getenv("DJANGO_SUPERUSER_PASSWORD")
    )
    print(f"Superuser {username} created.")
else:
    print(f"Superuser {username} already exists.")
'
fi

echo "Starting server..."
exec "$@"
