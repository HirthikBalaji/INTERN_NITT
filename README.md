# Order-to-Audit ERP System

A complete, production-grade manufacturing ERP system for a small-scale South Indian packaged-food manufacturer (Murukku, Mixture, Chips, Sweets).

## Project Overview

This system implements the Order-to-Audit workflow connecting:
- **Sales Loop**: Salesman order → Admin verification → Order approval → GST invoice → Dispatch → Inventory reduction → Payment collection → Receivables update
- **Production Loop**: Raw-material purchase → Raw-material inventory → BOM-based material issue → Production run → Actual output recording → Wastage recording → Finished-goods inventory increase → Planned-vs-actual variance → Cost-per-packet calculation

## Technology Stack

- **Frontend**: Next.js 14 (App Router), React 18, TypeScript (strict), Tailwind CSS, shadcn/ui, Recharts, React Hook Form, Zod, TanStack Query, NextAuth
- **Backend**: Python 3.12, Django 4.2 LTS, Django REST Framework, Django ORM, drf-spectacular, Pytest
- **Database**: PostgreSQL 16 with NUMERIC/DecimalField for monetary values
- **Infrastructure**: Native PostgreSQL + Redis 7 + Celery + Nginx (no Docker required)
- **Supporting**: WeasyPrint (PDF), OpenPyXL (Excel), Playwright (E2E tests)

## Architecture

Modular monolith with separate Django apps:
1. `accounts` - Authentication, roles, permissions, API tokens
2. `masters` - Master data (products, customers, suppliers, materials, UoM, prices)
3. `sales` - Sales orders, approvals, invoices, dispatches, returns
4. `purchases` - Purchase orders, receipts
5. `production` - BOM, production runs, material issues, output, wastage
6. `inventory` - Stock movements, balances, adjustments, batches
7. `costing` - Weighted-average valuation, production costing
8. `payments` - Payment recording, allocation, receivables, ageing
9. `gst` - GST calculation, invoice generation
10. `reports` - Monthly reports, exports
11. `audit` - Audit logging, business events

---

## Quick Start (native — no Docker)

### Prerequisites

- Python 3.12
- Node.js 20+
- PostgreSQL 16
- Redis 7

### 1. Configure

```bash
cp .env.example .env
# edit .env — set DJANGO_SECRET_KEY and NEXTAUTH_SECRET
```

### 2. Backend

```bash
cd backend
python3 -m venv venv
venv/bin/pip install -r requirements.txt

export POSTGRES_HOST=localhost
venv/bin/python manage.py migrate
venv/bin/python manage.py seed_benchmark      # optional demo data
venv/bin/python manage.py runserver 0.0.0.0:8000
```

### 3. Frontend

```bash
cd frontend
npm install
INTERNAL_API_URL=http://127.0.0.1:8000 \
NEXTAUTH_URL=http://localhost:3000 \
NEXTAUTH_SECRET=<same value as in .env> \
npm run dev
```

### 4. Background workers (optional)

```bash
cd backend
POSTGRES_HOST=localhost \
CELERY_BROKER_URL=redis://localhost:6379/0 \
CELERY_RESULT_BACKEND=redis://localhost:6379/0 \
venv/bin/celery -A config worker -l info

POSTGRES_HOST=localhost \
CELERY_BROKER_URL=redis://localhost:6379/0 \
CELERY_RESULT_BACKEND=redis://localhost:6379/0 \
venv/bin/celery -A config beat -l info
```

### 5. Access

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API docs (Swagger) | http://localhost:8000/api/docs/ |
| API schema | http://localhost:8000/api/schema/ |
| Liveness probe | http://localhost:8000/health/ |
| Readiness probe | http://localhost:8000/ready/ |

---

## Demo Credentials

| Role | Username | Password |
|------|----------|----------|
| Owner | owner | demo123 |
| Admin | admin | demo123 |
| Production Supervisor | supervisor | demo123 |
| Accountant | accountant | demo123 |
| Salesman A | salesman_a | demo123 |
| Salesman B | salesman_b | demo123 |

---

## Security Model

- **Backend is the authorization authority.** The frontend route guards are UX only; every API endpoint enforces its own role matrix (`backend/apps/core/permissions.py`), documented in [Business Rules](docs/business-rules.md).
- **Role matrix**: accountants are read-only on financial and inventory data; production users cannot access sales/payments; salesmen only see their assigned customers; posted documents are immutable.
- **No token in the browser.** The Django API token lives only inside the encrypted, HttpOnly NextAuth session cookie. The reverse proxy at `/api/backend/*` injects `Authorization: Token <key>` server-side.
- **Tokens rotate on every login** and expire after `API_TOKEN_MAX_AGE_HOURS` (default 12h). A password change revokes every outstanding token.
- **Rate limiting** on anonymous, per-user, auth and API scopes (all env-configurable).
- **Production guards**: the app refuses to start in production with `DEBUG=True`, a weak/missing secret key, or wildcard `ALLOWED_HOSTS`.
- **Security headers** (HSTS, nosniff, frame-deny, referrer policy, COOP/CORP) on the frontend and the Django responses.

---

## Production Deployment

See the full **[Runbook](docs/runbook.md)** for deployment, backup/restore, secret rotation and incident response.

Minimum production environment:

```bash
export ENVIRONMENT=production
export DEBUG=False
export DJANGO_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(64))')"
export ALLOWED_HOSTS=erp.example.com
export SESSION_COOKIE_SECURE=True
export CSRF_COOKIE_SECURE=True
export SECURE_SSL_REDIRECT=True
export NEXTAUTH_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(64))')"
export NEXTAUTH_URL=https://erp.example.com
export INTERNAL_API_URL=http://127.0.0.1:8000
```

See [`.env.example`](.env.example) for the complete variable reference.

---

## Testing

```bash
# Backend
cd backend
POSTGRES_HOST=localhost venv/bin/pytest -q

# Migration drift check
POSTGRES_HOST=localhost venv/bin/python manage.py makemigrations --check --dry-run

# Schema generation
POSTGRES_HOST=localhost venv/bin/python manage.py spectacular --file schema.yml

# Frontend
cd frontend
npx tsc --noEmit
npm run lint
npm run build

# E2E tests
cd frontend && npx playwright test
```

CI runs all of the above on every push — see [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

---

## Benchmark Scenario

The system includes a mandatory benchmark test with Murukku 200g production:
- Opening stock: 100kg flour, 30L oil, 5kg spice, 500 pouches, 30 cartons, 50 finished packets
- Purchase: 60kg flour at ₹45/kg
- Production: 200 expected packets, 188 actual, 6 damaged pouches, 9 cartons
- Sales: Retailer A (TN) 150 packets, Distributor B (KA) 120 packets
- Payment: ₹4,000 from Retailer A
- Costs: Labour ₹1,200, Gas/Power ₹600

Expected results verified by automated tests.

---

## Documentation

- [Architecture](docs/architecture.md)
- [Database Design](docs/database-design.md)
- [API Documentation](docs/api-documentation.md)
- [Business Rules](docs/business-rules.md)
- [Design Note](docs/design-note.md)
- [Demo Script](docs/demo-script.md)
- [Production Runbook](docs/runbook.md)

---

## Key Features

### Inventory Engine (Ledger-Based)
- Immutable stock movements as source of truth
- Materialized balances for performance
- Atomic transactions with row-level locking
- Full traceability from source document to stock change
- Weighted average cost valuation
- Batch tracking

### BOM & Production Management
- Versioned Bills of Materials
- Unit conversion service (kg/g, L/ml, pcs/pkt/ctn)
- Standard vs actual consumption tracking
- Yield variance calculation with configurable tolerance
- Wastage and damaged packaging recording
- Production costing with per-packet breakdown

### Sales & GST Compliance
- Mobile-first salesman interface
- Order lifecycle management
- GST invoice generation (CGST/SGST/IGST)
- Intra/inter-state determination
- Financial-year aware, gap-free document numbering (PostgreSQL sequences)
- PDF invoice generation

### Financial Management
- Payment recording with multiple modes
- FIFO auto-allocation to invoices
- Customer receivable ageing
- Expense tracking with cost allocation

### Reporting & Audit
- 17 standard report types
- CSV, Excel, PDF export
- GSTR-1 & GSTR-3B structured data
- Complete audit trail
- Business event timeline

### Operational Readiness
- Liveness (`/health/`) and readiness (`/ready/`) probes
- JSON structured logging in production
- Environment-driven configuration with production safety checks
- Backup/restore and secret-rotation runbook
- CI pipeline (Django checks, schema, migrations, pytest, tsc, lint, build)

---

## License

MIT License - See LICENSE file for details.
