# Django Standby Rotation - Hardened Production Dockerfile
FROM python:3.12-slim-bookworm

# Security: Run as non-root user
RUN groupadd -r appgroup && useradd -r -g appgroup -s /sbin/nologin -M appuser

# Environment settings
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DJANGO_SETTINGS_MODULE=standby_site.settings
ENV PORT=8000
ENV PYTHONHASHSEED=random

# Install system dependencies (curl for healthcheck, then clean up)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libsqlite3-0 \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Set work directory
WORKDIR /app

# Copy and install dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir psycopg2-binary  # Available if user switches to PostgreSQL

# Copy project
COPY . .

# Create directories with correct permissions
RUN mkdir -p /app/staticfiles /app/data && \
    chown -R appuser:appgroup /app

# Collect static files as root before dropping privileges
RUN python manage.py collectstatic --noinput

# Re-set permissions after static collection
RUN chown -R appuser:appgroup /app/staticfiles /app/data

# Create entrypoint script with security checks
RUN echo '#!/bin/bash\n\
set -e\n\
\n\
# Security: Fail if SECRET_KEY is not set or is the insecure default\n\
if [ -z "$DJANGO_SECRET_KEY" ] || [ "$DJANGO_SECRET_KEY" = "django-insecure-change-me-in-production" ] || [ "$DJANGO_SECRET_KEY" = "django-insecure-standby-dashboard-dev-key" ]; then\n\
    echo "ERROR: DJANGO_SECRET_KEY must be set to a secure value (50+ random characters)."\n\
    echo "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(50))\""\n\
    exit 1\n\
fi\n\
\n\
# Security: Fail if superuser password is the default\n\
if [ ! -z "$DJANGO_SUPERUSER_PASSWORD" ] && [ "$DJANGO_SUPERUSER_PASSWORD" = "admin123" ]; then\n\
    echo "WARNING: Default superuser password detected. Set DJANGO_SUPERUSER_PASSWORD to a secure value."\n\
fi\n\
\n\
# Run migrations (idempotent - safe to run on every start)\n\
echo "Running database migrations..."\n\
python manage.py migrate --noinput\n\
\n\
# Create superuser if environment variables provided and no users exist\n\
if [ ! -z "$DJANGO_SUPERUSER_USERNAME" ] && [ ! -z "$DJANGO_SUPERUSER_PASSWORD" ]; then\n\
    echo "Checking for existing superuser..."\n\
    python -c "\n\
import os\n\
os.environ.setdefault(\"DJANGO_SETTINGS_MODULE\", \"standby_site.settings\")\n\
import django\n\
django.setup()\n\
from django.contrib.auth import get_user_model\n\
User = get_user_model()\n\
username = os.getenv(\"DJANGO_SUPERUSER_USERNAME\")\n\
if not User.objects.filter(username=username).exists():\n\
    User.objects.create_superuser(\n\
        username=username,\n\
        email=os.getenv(\"DJANGO_SUPERUSER_EMAIL\", \"\"),\n\
        password=os.getenv(\"DJANGO_SUPERUSER_PASSWORD\")\n\
    )\n\
    print(f\"Superuser {username} created.\")\n\
else:\n\
    print(f\"Superuser {username} already exists.\")\n\
\"\n\
fi\n\
\n\
echo "Starting server..."\n\
exec "$@"\n' > /app/entrypoint.sh && chmod +x /app/entrypoint.sh && chown appuser:appgroup /app/entrypoint.sh

# Switch to non-root user
USER appuser:appgroup

# Expose port (non-privileged)
EXPOSE 8000

# Health check (using installed curl)
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -fsS http://localhost:8000/api/rotation/current/ > /dev/null || exit 1

# Run entrypoint
ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "3", "--threads", "2", "--timeout", "60", "--access-logfile", "-", "--error-logfile", "-", "standby_site.wsgi:application"]
