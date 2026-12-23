from fastapi import FastAPI

from app.config import get_settings
from app.errors import register_error_handlers, request_id_middleware
from app.routers import applications, auth, companies, contacts, reminders, stats

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description=(
        "Track job and internship applications: companies, an "
        "application status pipeline with a full audit trail, "
        "contacts, reminders and funnel statistics.\n\n"
        "Register, log in to get a JWT, then click **Authorize** and "
        "paste the token to try the endpoints."
    ),
    version="0.6.0",
    openapi_tags=[
        {"name": "auth", "description": "Registration, login, profile"},
        {"name": "companies", "description": "Companies you apply to"},
        {
            "name": "applications",
            "description": "Applications, filtering and status pipeline",
        },
        {"name": "contacts", "description": "People at companies"},
        {"name": "reminders", "description": "Follow-up reminders"},
        {"name": "stats", "description": "Overview and funnel statistics"},
        {"name": "meta", "description": "Health and service info"},
    ],
)

app.middleware("http")(request_id_middleware)
register_error_handlers(app)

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
