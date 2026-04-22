# Docker Deployment Guide - Security Hardened

## ⚠️ Security Checklist Before Production

- [ ] Generated strong `DJANGO_SECRET_KEY` (50+ random characters)
- [ ] Changed default superuser password
- [ ] Set `DJANGO_ALLOWED_HOSTS` to your actual domain(s)
- [ ] Configured HTTPS (required for secure cookies)
- [ ] Restricted `.env` file permissions: `chmod 600 .env`
- [ ] Enabled firewall rules (only ports 80/443 exposed)

## Quick Start (Development)

**WARNING:** The container will **FAIL TO START** without a proper SECRET_KEY.

1. **Generate a secure secret key:**
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

2. **Copy environment file and configure securely:**
   ```bash
   cp .env.example .env
   chmod 600 .env  # Restrict permissions
   # Edit .env - set DJANGO_SECRET_KEY and change the admin password!
   ```

3. **Build and start:**
   ```bash
   docker-compose up -d
   ```

4. **Access the application:**
   - Public Board: http://localhost:8000/
   - Admin Dashboard: http://localhost:8000/dashboard/

## Production Deployment (with Nginx + Security Hardening)

```bash
# 1. Ensure .env has production values (DEBUG=False, proper SECRET_KEY, domain in ALLOWED_HOSTS)

# 2. Deploy with nginx reverse proxy
docker-compose --profile production up -d

# 3. Verify container is healthy
docker-compose ps
```

Access via port 80 with Nginx reverse proxy providing:
- Security headers (X-Frame-Options, X-Content-Type-Options, etc.)
- Static file serving
- Hidden file blocking

## Security Features

### Container Hardening
- **Non-root user**: App runs as `appuser` (not root)
- **Read-only filesystem**: Container root is read-only
- **No new privileges**: Prevents privilege escalation
- **Tmpfs mounts**: `/tmp` mounted with `noexec,nosuid`
- **Resource limits**: CPU (1.0) and memory (512M) constrained
- **Security scanning**: Minimal attack surface with slim Python image

### Network Security
- **No direct container exposure**: Web service not bound to host port (uses `expose`)
- **Nginx reverse proxy**: Required for external access in production
- **Security headers**: X-Frame-Options, CSP, HSTS (when enabled)

### Application Security
- **Secret key validation**: Container fails to start with default/empty SECRET_KEY
- **Debug mode**: Defaults to False (production-safe)
- **Secure cookies**: Available via environment variables after HTTPS setup
- **HSTS**: Available after HTTPS confirmed working

## Data Persistence

- **Database**: SQLite stored in `./data/db.sqlite3` (host) → `/app/data/db.sqlite3` (container)
- **Backups**: Database persists across container restarts/rebuilds
- **Static files**: Collected in Docker volume `staticfiles`

**Backup strategy:**
```bash
# Automated daily backup via cron
0 2 * * * cp /path/to/data/db.sqlite3 /path/to/backups/standby-$(date +\%Y\%m\%d).sqlite3
```

## Management Commands

```bash
# View logs
docker-compose logs -f web

# Create another superuser
docker-compose exec web python manage.py createsuperuser

# Run migrations manually (usually automatic on start)
docker-compose exec web python manage.py migrate

# Backup database
cp ./data/db.sqlite3 ./backup-$(date +%Y%m%d).sqlite3

# Shell into container (debugging)
docker-compose exec web sh

# Restart services
docker-compose restart

# Stop everything
docker-compose down

# Stop and remove ALL data (WARNING: irreversible!)
docker-compose down -v
rm -rf ./data
```

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DJANGO_SECRET_KEY` | **YES** | (none) | **FAILS if not set.** 50+ char random string |
| `DJANGO_DEBUG` | No | `False` | Set `True` only for debugging |
| `DJANGO_ALLOWED_HOSTS` | No | `localhost` | Comma-separated domains |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | No | (none) | Required for HTTPS: `https://domain.com` |
| `DJANGO_SUPERUSER_USERNAME` | No | `admin` | Admin username |
| `DJANGO_SUPERUSER_PASSWORD` | No | `changeme-immediately` | **Change this!** |
| `DJANGO_SECURE_COOKIES` | No | `0` | Set to `1` after HTTPS enabled |
| `DJANGO_SECURE_HSTS_SECONDS` | No | `0` | Set to `31536000` after HTTPS confirmed |

## HTTPS / SSL Setup

### Option 1: Reverse Proxy (Recommended)
Place this container behind a reverse proxy (nginx, Traefik, Caddy) that handles SSL termination.

### Option 2: Let's Encrypt with Nginx
```bash
# 1. Create certs directory
mkdir certs

# 2. Obtain certificates (using certbot or similar)
# Place fullchain.pem and privkey.pem in ./certs/

# 3. Update nginx.conf to listen on 443 with SSL
# 4. Uncomment SSL volume mount in docker-compose.yml
# 5. Set DJANGO_CSRF_TRUSTED_ORIGINS=https://your-domain.com
# 6. Set DJANGO_SECURE_COOKIES=1 and DJANGO_SECURE_HSTS_SECONDS=31536000
```

### Enable Secure Cookies (After HTTPS)
```bash
# In .env:
DJANGO_CSRF_TRUSTED_ORIGINS=https://your-domain.com
DJANGO_SECURE_COOKIES=1
DJANGO_SECURE_HSTS_SECONDS=31536000
```

Then restart: `docker-compose restart`

## Updating After Code Changes

```bash
# 1. Backup database first
cp ./data/db.sqlite3 ./backup-$(date +%Y%m%d-%H%M%S).sqlite3

# 2. Pull/build new version
docker-compose down
docker-compose pull  # If using prebuilt image
docker-compose build --no-cache  # If building locally

# 3. Start with new version
docker-compose up -d

# 4. Verify health
docker-compose ps
```

Database and static files persist across updates.

## Security Audit

Run this checklist periodically:

```bash
# 1. Check for exposed secrets in logs
docker-compose logs web | grep -i "password\|secret\|key"

# 2. Verify non-root execution
docker-compose exec web ps aux

# 3. Check file permissions
docker-compose exec web ls -la /app/

# 4. Scan for vulnerabilities (requires docker scout or similar)
docker scout quickview standby-rotation-web
```

## Troubleshooting

### Container fails to start with "SECRET_KEY must be set"
You didn't set `DJANGO_SECRET_KEY` in `.env`. Generate one and add it.

### CSRF verification failed
Add your domain to `DJANGO_CSRF_TRUSTED_ORIGINS` (include https:// prefix).

### Static files not loading
Run `docker-compose exec web python manage.py collectstatic --noinput`

### Permission denied errors
Ensure the `./data` directory is writable:
```bash
chmod 755 ./data
```
