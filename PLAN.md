# Job Application Tracker API — Project Plan

**Goal:** A clean, backend-only FastAPI + PostgreSQL project that proves backend
fundamentals: authentication, relational data modelling, filtering/pagination,
migrations, tests and CI. No frontend — the API, its docs and its test suite
are the product.

**Why this project:** Bhumika's existing repos (CodeGuardAI, ChronoVault,
RentEase) prove full-stack building. This one isolates backend depth, which is
what software-engineering internship interviews probe. It is also personally
useful during her own internship search.

**Timeline:** ~7 days at 1–2 hours/day. Each day ends with something committed
and green in CI.

## Stack

- Python 3.12, FastAPI, Pydantic v2
- PostgreSQL (Neon for deployment, Docker Compose locally)
- SQLAlchemy 2.0 + Alembic migrations
- JWT auth (access token, hashed passwords with bcrypt/argon2)
- pytest + httpx test client, coverage report
- Docker, GitHub Actions CI, Render deployment

## Data model

- **User** — id, email (unique), password_hash, created_at
- **Company** — id, name, website, location, notes, owner_id
- **Application** — id, company_id, owner_id, role_title, job_url, source
  (LinkedIn/company site/referral…), status (saved → applied → screening →
  interview → offer / rejected / withdrawn), applied_date, deadline,
  salary_range, notes, created_at, updated_at
- **StatusEvent** — id, application_id, old_status, new_status, changed_at
  (audit trail; powers "time in each stage" stats)
- **Contact** — id, company_id, name, role, email, linkedin_url
- **Reminder** — id, application_id, remind_at, message, done

Every row is owner-scoped: users only ever see their own data. That rule is
enforced in the service layer and covered by tests (user A cannot read,
update or delete user B's records — returns 404, not 403, to avoid leaking
existence).

## API surface (v1)

Auth
- `POST /auth/register`, `POST /auth/login`, `GET /auth/me`

Companies
- `POST /companies`, `GET /companies`, `GET /companies/{id}`,
  `PATCH /companies/{id}`, `DELETE /companies/{id}`

Applications
- `POST /applications`, `GET /applications` (filter by status, company,
  source, applied-date range; search by role/company; sort by deadline or
  applied date; paginate with limit/offset and total count)
- `GET /applications/{id}`, `PATCH /applications/{id}`,
  `DELETE /applications/{id}`
- `PATCH /applications/{id}/status` — validates allowed transitions and
  writes a StatusEvent

Contacts & reminders
- `POST /companies/{id}/contacts`, `GET /companies/{id}/contacts`
- `POST /applications/{id}/reminders`, `GET /reminders?due_before=...`,
  `PATCH /reminders/{id}` (mark done)

Stats (the data-flavoured endpoints)
- `GET /stats/overview` — counts by status, applications per week,
  response rate, interview rate
- `GET /stats/funnel` — conversion between stages using StatusEvents

Cross-cutting
- Consistent error shape: `{ "error": { "code", "message", "details" } }`
- Request validation via Pydantic; 422s mapped into the same error shape
- OpenAPI docs at `/docs` with examples for every endpoint
- `GET /health` for deployment checks

## Build order

**Day 1 — Skeleton & CI**
Repo, project layout (`app/`, `tests/`), FastAPI hello-world, Docker Compose
with PostgreSQL, GitHub Actions running pytest on every push. README stub
with setup instructions. Commit early; CI green from day one.

**Day 2 — Auth**
User model + Alembic migration, register/login, JWT issuing and
verification, `GET /auth/me`, password hashing. Tests: register, duplicate
email rejected, login wrong password, protected route without token.

**Day 3 — Companies & applications CRUD**
Models, migrations, create/read/update/delete with owner scoping.
Tests include cross-user isolation (404s) for every resource.

**Day 4 — Filtering, search, pagination, status transitions**
Query parameters, sorting, total counts. Status transition rules
(e.g. cannot go from rejected back to interview without reopening) +
StatusEvent audit trail. Tests for each filter and illegal transitions.

**Day 5 — Contacts, reminders, stats**
Remaining resources, due-reminder query, overview + funnel stats computed
in SQL (not Python loops). Tests with seeded data asserting exact numbers.

**Day 6 — Polish**
Error-shape middleware, OpenAPI examples, seed script with fictional demo
data, coverage report (aim 85%+), README with architecture diagram,
endpoint table, local setup, and design decisions section.

**Day 7 — Deploy & showcase**
Deploy to Render + Neon, verify `/docs` and `/health` live, add CI and
coverage badges, topics (fastapi, postgresql, rest-api, jwt, pytest),
pin the repo, add it to the profile README.

## Definition of done

- [ ] All endpoints above working, documented in OpenAPI with examples
- [ ] Owner isolation enforced and tested
- [ ] Migrations run cleanly from an empty database
- [ ] pytest suite green in CI, coverage ≥ 85%
- [ ] Deployed with a public `/docs` link in the README
- [ ] README explains 3 design decisions (404 vs 403, status audit trail,
      SQL-side stats) — these are the interview talking points

## Stretch goals (only after v1 ships)

- CSV export of applications
- Email reminder job (scheduled task)
- Rate limiting on auth endpoints
- Refresh tokens with rotation
