# Production Runbook — Order-to-Audit ERP

Native deployment (no Docker). PostgreSQL 16 + Redis 7 + Django/Gunicorn +
Next.js standalone + Celery.

---

## 1. Services

| Service | Port | Health check |
|---|---|---|
| Nginx (TLS terminator + static) | 80/443 | `curl -I https://erp.example.com` |
| Gunicorn (Django API) | 8000 | `curl -fsS http://127.0.0.1:8000/health/` |
| Next.js (frontend) | 3000 | `curl -fsS http://127.0.0.1:3000/login` |
| PostgreSQL | 5432 | `pg_isready -h localhost -U postgres` |
| Redis | 6379 | `redis-cli ping` → `PONG` |
| Celery worker | — | `celery -A config inspect ping` |
| Celery beat | — | process check |

### Start / stop

```bash
# Backend (production)
cd backend
export POSTGRES_HOST=localhost ENVIRONMENT=production DEBUG=False
gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 4 \
  --timeout 120 --access-logfile - --error-logfile -

# Frontend
cd frontend
npm run build && npm run start   # binds :3000

# Celery
celery -A config worker -l info --concurrency 4
celery -A config beat -l info
```

> Run everything under a supervisor (systemd units or `supervisord`) so the
> processes restart on failure.

---

## 2. Health & readiness

| Probe | Meaning | Expected |
|---|---|---|
| `GET /health/` | Process liveness — no dependency checks | `200 {"status":"ok"}` |
| `GET /ready/` | Dependency readiness — DB `SELECT 1` + Redis round-trip | `200 {"status":"ready","checks":{...}}` |

Point the load balancer's health check at `/health/` and the deployment gate at
`/ready/`. A failing `/ready/` means **do not** send traffic to this instance.

---

## 3. Deployment runbook

```bash
# 0. Preflight
cd backend && venv/bin/python manage.py check --deploy

# 1. Back up (see §4) — always before a migration

# 2. Pull code
git pull --ff-only

# 3. Install dependencies
cd backend && venv/bin/pip install -r requirements.txt
cd frontend && npm ci

# 4. Migrations (with a lock so only one instance migrates)
cd backend && venv/bin/python manage.py migrate --noinput

# 5. Verify no drift
venv/bin/python manage.py makemigrations --check --dry-run

# 6. Build frontend
cd frontend && npm run build

# 7. Restart (systemd)
sudo systemctl restart nitt-web nitt-celery nitt-celery-beat

# 8. Smoke test
curl -fsS http://127.0.0.1:8000/health/
curl -fsS http://127.0.0.1:8000/ready/
curl -fsS http://127.0.0.1:8000/api/docs/ >/dev/null
```

### Rollback

```bash
cd backend && venv/bin/python manage.py migrate <previous_migration>
git checkout <previous_tag> && git pull --ff-only
sudo systemctl restart nitt-web nitt-celery
```

---

## 4. Backup & restore

### Backup

```bash
export PGPASSWORD="$POSTGRES_PASSWORD"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR=/var/backups/nitt
mkdir -p "$BACKUP_DIR"

pg_dump -h "$POSTGRES_HOST" -U "$POSTGRES_USER" \
  --format=custom --compress=9 --no-owner \
  -f "$BACKUP_DIR/nitt_$TIMESTAMP.dump" "$POSTGRES_DB"

# Checksum so restores can be verified
sha256sum "$BACKUP_DIR/nitt_$TIMESTAMP.dump" > "$BACKUP_DIR/nitt_$TIMESTAMP.dump.sha256"
```

Keep **daily** backups for 14 days, **weekly** for 8 weeks, **monthly** for 12
months. Off-site copies are mandatory.

### Restore

```bash
export PGPASSWORD="$POSTGRES_PASSWORD"
sudo systemctl stop nitt-web nitt-celery

createdb -h "$POSTGRES_HOST" -U "$POSTGRES_USER" "$POSTGRES_DB" || true
pg_restore -h "$POSTGRES_HOST" -U "$POSTGRES_USER" \
  --clean --if-exists --no-owner --dbname="$POSTGRES_DB" \
  "$BACKUP_DIR/nitt_<timestamp>.dump"

cd backend && venv/bin/python manage.py migrate --noinput
sudo systemctl start nitt-web nitt-celery
curl -fsS http://127.0.0.1:8000/ready/
```

### Verify a backup before relying on it

```bash
sha256sum -c "$BACKUP_DIR/nitt_$TIMESTAMP.dump.sha256"
pg_restore --list "$BACKUP_DIR/nitt_$TIMESTAMP.dump" | head -20
```

---

## 5. Logging

- Development: human-readable console format.
- Production: **JSON** structured logs (`backend/apps/core/logging.py`),
  one object per line, ready for Loki/Elasticsearch/CloudWatch.
- Ship stdout/stderr to the journal (systemd) or a container log driver.
- Rotate daily and keep 14 days.

Useful fields: `timestamp`, `level`, `logger`, `message`, plus `exc_info` on
errors.

---

## 6. Secret rotation

| Secret | How to rotate | Impact |
|---|---|---|
| `DJANGO_SECRET_KEY` | Set a new value, restart all Django processes | Invalidates sessions and signed values |
| `NEXTAUTH_SECRET` | Set a new value, restart Next.js | Invalidates all sessions (users re-login) |
| API tokens | Rotated automatically on every login; expire after `API_TOKEN_MAX_AGE_HOURS` | Users re-login after the max age |
| PostgreSQL password | `ALTER USER postgres WITH PASSWORD '…'` then update `.env` | Connection reset |
| Redis password | `CONFIG SET requirepass …` then update `REDIS_URL` | Cache + Celery reconnect |

After rotating the Django secret key, previously issued API tokens stay valid
(they are stored server-side); password changes explicitly revoke them.

---

## 7. Common incidents

### Readiness failing

```bash
pg_isready -h localhost -U postgres
redis-cli ping
cd backend && venv/bin/python manage.py check --database default
```

`/ready/` reports which dependency failed in its `checks` object.

### "Only posted payments can be allocated"

The payment row was stale; allocation now re-reads it under
`select_for_update()`. If you hit this on a cached object, reload the payment
before allocating.

### "relation \"docseq_<key>\" does not exist"

Document sequences are created lazily. Restart the backend so the sequence
bootstrap runs, then retry.

### Rate limiting (HTTP 429)

Throttle rates are environment-driven. Check `AUTH_THROTTLE_RATE`,
`ANON_THROTTLE_RATE`, `USER_THROTTLE_RATE` in `.env`. The auth scope defaults
to `10/min` — repeated failed logins will trigger it.

### Password changed but user still logged in

Password changes delete all outstanding API tokens and the NextAuth session
cookie is cleared on the next request. Users must sign in again.

---

## 8. Monitoring checklist

- [ ] `/health/` returns 200 every 10s
- [ ] `/ready/` returns 200 before the load balancer adds the instance
- [ ] PostgreSQL connections below 80% of `max_connections`
- [ ] Redis memory below `maxmemory`
- [ ] Celery queue depth stable
- [ ] Error rate (5xx) below 1% of requests
- [ ] P95 API latency within budget
- [ ] Daily backup present and checksum-verified
- [ ] Disk usage below 80%
