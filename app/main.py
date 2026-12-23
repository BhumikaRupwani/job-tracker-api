from fastapi import FastAPI

from app.config import get_settings
from app.routers import applications, auth, companies, contacts, reminders, stats

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description=(
        "Track job and internship applications: companies, application "
        "status pipeline, contacts, reminders and funnel statistics."
    ),
    version="0.5.0",
)

app.include_router(auth.router)
app.include_router(companies.router)
app.include_router(applications.router)
app.include_router(contacts.router)
app.include_router(reminders.router)
app.include_router(stats.router)


@app.get("/", tags=["meta"])
def root() -> dict:
    return {
        "name": settings.app_name,
        "version": app.version,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok", "environment": settings.environment}
