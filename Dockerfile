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

# Copy entrypoint script
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh && chown appuser:appgroup /app/entrypoint.sh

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
