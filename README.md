# NexusERP — Enterprise Multi-Company SaaS Platform

An Odoo-inspired, **single-enterprise multi-company ERP platform** built with:

- **Frontend:** Next.js 16 (App Router, TypeScript), **Tailwind CSS v4**, `lucide-react`
- **Backend:** FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, PyJWT, bcrypt
- **Database:** PostgreSQL 16 (with SQLite compatibility for isolated unit tests)
- **Security:** Sliding-window API & auth rate limiting, hardened HTTP security headers, strict CORS, RBAC enforcement on every endpoint, request ID correlation, and immutable audit logs
- **Deployment:** Full Docker Compose stack + local development scripts

---

## Modules Included

| Module | Route | Capabilities |
| :--- | :--- | :--- |
| **Executive Dashboard** | `/dashboard` | Live multi-company KPIs, sales pipeline bar chart, task breakdown, low-stock alerts, recent invoices, audit feed |
| **CRM & Sales** | `/crm` | Kanban deal pipeline, lead-to-customer conversion, customer directory, sales orders with auto stock deduction & one-click invoicing |
| **Inventory & Warehouses** | `/inventory` | SKU catalog, reorder-point low-stock detection, multi-warehouse hub management, immutable stock move ledger |
| **Purchasing & Vendors** | `/purchasing` | Vendor directory, purchase orders, manager approval, automated warehouse stock receipt |
| **Invoicing & Accounting** | `/accounting` | Customer invoices, send & record partial/full payments, expense submissions with approve/reject workflow |
| **HR & People** | `/hr` | Employee directory, department budgets, leave request workflow with manager approval |
| **Projects & Tasks** | `/projects` | Project progress cards, interactive Kanban task board, employee timesheets |
| **Administration & RBAC** | `/admin` | Multi-company subsidiaries, user invitations, company-scoped role assignments, **live RBAC permission matrix**, immutable audit logs |

---

## Quick Start (Docker Compose)

```bash
cd nexuserp
cp .env.example .env
# Edit JWT_SECRET_KEY before deploying to production: openssl rand -hex 32
docker compose up --build
```

- **Frontend:** http://localhost:3000
- **FastAPI OpenAPI Docs:** http://localhost:8000/docs (automatically disabled when `APP_ENV=production`)
- **Health Check:** http://localhost:8000/health

On startup, the backend container automatically runs `alembic upgrade head` and `python -m app.db.seed` (idempotent).

---

## Quick Start (Local Development)

```bash
# 1. Create backend virtualenv & install deps
cd nexuserp/backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 2. Install frontend dependencies
cd ../frontend && npm install

# 3. Start PostgreSQL, migrate, seed, and launch both servers
cd ..
./scripts/start-local.sh
```

---

## Demo Accounts (All use password `Nexus@2026`)

| Role | Email | Access Scope |
| :--- | :--- | :--- |
| **Super Admin** | `admin@nexuserp.io` | Full access across all 3 subsidiaries (`HQ`, `EU`, `MENA`) & RBAC matrix |
| **Sales Manager** | `sales@nexuserp.io` | CRM full, Inventory view, Invoicing view/write (`HQ` & `EU`) |
| **Inventory Manager** | `inventory@nexuserp.io` | Inventory & Purchasing full (`HQ`) |
| **Finance Manager** | `finance@nexuserp.io` | Accounting full + expense/PO approvals (`HQ` & `EU`) |
| **HR Manager** | `hr@nexuserp.io` | Employees, departments & leave approvals (`HQ` & `MENA`) |
| **Project Manager** | `projects@nexuserp.io` | Projects, Kanban boards & timesheets (`HQ`) |

---

## Security & Architecture Highlights

- **Multi-Company Isolation:** Every operational table inherits `CompanyScopedMixin` (`company_id`). Active company is resolved from `X-Company-Id` and verified against the authenticated user's company memberships on every request.
- **Granular RBAC:** 21 `module:action` permissions enforced server-side via `require_permission("...")` and reflected in the UI via `can("...")`.
- **Rate Limiting (`app/core/rate_limit.py` & `app/core/middleware.py`):**
  - Pluggable sliding-window store (`RateLimitStore` protocol — drop in Redis via `REDIS_URL` for multi-replica scaling).
  - Brute-force protection on `/auth/login` and `/auth/register` (`RATE_LIMIT_AUTH_PER_MINUTE=15`).
  - General API limit (`RATE_LIMIT_API_PER_MINUTE=120`) returning `429` with `Retry-After` and `X-RateLimit-*` headers.
- **HTTP Security Headers:** Both FastAPI and Next.js emit `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Permissions-Policy`. FastAPI also adds `Strict-Transport-Security` in production and `X-Request-Id` tracing headers.
- **Authentication:** `bcrypt` password hashing (12 rounds), short-lived JWT access tokens + automatic refresh token rotation in `src/lib/api.ts`.
- **Audit Trail:** Every mutation records an entry in `audit_logs` with actor, company, action, entity type/ID, summary, and UTC timestamp.

---

## Running Tests

```bash
cd nexuserp/backend
.venv/bin/pytest -v
```

```bash
cd nexuserp/frontend
npm run build
```
