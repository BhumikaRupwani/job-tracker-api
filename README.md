# Job Application Tracker API

A backend-only REST API for tracking job and internship applications:
companies, an application status pipeline, contacts, reminders and funnel
statistics. Built with FastAPI and PostgreSQL, with JWT authentication,
Alembic migrations, a pytest suite and GitHub Actions CI.

> Status: in development (Day 4 — auth, CRUD, filtering/search/pagination, status pipeline with audit trail). Resources
> land over the coming days; see the build plan in the repo history.

## Quick start

```bash
docker compose up --build
```

Then open http://localhost:8000/docs for interactive API documentation, or
http://localhost:8000/health for the health check.

## Local development (without Docker for the API)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
docker compose up -d db   # PostgreSQL only
uvicorn app.main:app --reload
```

## Tests

```bash
pytest -q --cov=app
```

## Tech stack

Python 3.12 · FastAPI · Pydantic · SQLAlchemy · Alembic · PostgreSQL ·
pytest · Docker · GitHub Actions
