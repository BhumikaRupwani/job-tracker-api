# Job Application Tracker API

[![CI](https://github.com/BhumikaRupwani/job-tracker-api/actions/workflows/ci.yml/badge.svg)](https://github.com/BhumikaRupwani/job-tracker-api/actions/workflows/ci.yml)

A backend-only REST API for tracking job and internship applications:
companies, applications with a status pipeline and full audit trail,
contacts, follow-up reminders, and funnel statistics.

Built to demonstrate clean backend engineering: JWT authentication,
owner-scoped data access, relational modelling with migrations,
filtering/search/pagination, and a tested, CI-backed codebase.

**Live demo:** https://job-tracker-api-bhumika.onrender.com · **Interactive docs:** https://job-tracker-api-bhumika.onrender.com/docs

Try it with the seeded demo account: `demo@example.com` / `demo-password` (log in via `POST /auth/login`, then use the Authorize button in the docs). Free-tier hosting may take up to a minute to wake on the first request.

## Tech stack

- **Python 3.12 · FastAPI · Pydantic v2**
- **PostgreSQL** (Neon in production) via **SQLAlchemy 2.0**, migrations with **Alembic**
- **JWT** bearer authentication, PBKDF2-HMAC-SHA256 password hashing
- **pytest + httpx** test suite with coverage gate (90%)
- **Docker / Docker Compose**, **GitHub Actions** CI

## Features

- Register / log in / profile with JWT auth
- Companies CRUD
- Applications CRUD with filtering (status, company, source, date range),
  search across role and company, sorting and pagination
- Status pipeline (`saved → applied → screening → interview → offer`,
  with `rejected` / `withdrawn` exits and reopening); illegal transitions
  are rejected and every change is recorded in an audit trail
- Contacts per company, reminders per application with due-date filtering
- Statistics: totals by status, applications per week, response and
  interview rates, and a stage-by-stage funnel with conversion rates
- Consistent error shape (`{"error": {"code", "message", "details"}}`)
  and `X-Request-ID` on every response

## Design decisions

- **404, not 403, for other users' data.** Every query is owner-scoped;
  asking for someone else's record returns "not found" so the API never
  confirms that another user's data exists.
- **Funnel stats come from the audit trail**, not current status, so an
  application rejected after interview still counts as having reached
  interview.
- **PBKDF2 from the standard library** (600,000 iterations, per-user
  salt) instead of a native bcrypt dependency — no build toolchain
  needed in Docker, and the parameters follow OWASP guidance.
- **Migrations, not `create_all`** — the schema evolves through Alembic
  revisions that are reviewed and reversible.

## Run locally

With Docker (API + PostgreSQL):

```bash
docker compose up --build
```

Or directly:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env        # set DATABASE_URL and JWT_SECRET
alembic upgrade head
python -m scripts.seed      # optional demo data
uvicorn app.main:app --reload
```

Then open http://localhost:8000/docs. Demo login after seeding:
`demo@example.com` / `demo-password`.

## Tests

```bash
pytest -q --cov=app --cov-report=term-missing
```

The suite covers auth, CRUD, owner isolation, filtering/search/
pagination, status transitions and history, contacts, reminders,
statistics and the error format. CI runs it on every push.

## API overview

| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register` · `POST /auth/login` · `GET /auth/me` |
| Companies | `POST/GET /companies` · `GET/PATCH/DELETE /companies/{id}` |
| Applications | `POST/GET /applications` · `GET/PATCH/DELETE /applications/{id}` · `PATCH /applications/{id}/status` · `GET /applications/{id}/history` |
| Contacts | `POST/GET /companies/{id}/contacts` · `DELETE /contacts/{id}` |
| Reminders | `POST /applications/{id}/reminders` · `GET /reminders` · `PATCH/DELETE /reminders/{id}` |
| Stats | `GET /stats/overview` · `GET /stats/funnel` |

## Licence

MIT — see [LICENSE](LICENSE).
