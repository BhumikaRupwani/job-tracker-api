"""Seed a demo user with sample data.

Usage:
    python -m scripts.seed

Creates demo@example.com / demo-password with a few companies,
applications at different pipeline stages, a contact and a reminder.
Safe to re-run: it exits if the demo user already exists.
"""

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select

from app.database import SessionLocal
from app.models import (
    Application,
    ApplicationStatus,
    Company,
    Contact,
    Reminder,
    StatusEvent,
    User,
)
from app.security import hash_password

DEMO_EMAIL = "demo@example.com"


def seed() -> None:
    db = SessionLocal()
    try:
        if db.scalar(select(User).where(User.email == DEMO_EMAIL)):
            print("Demo user already exists, nothing to do.")
            return

        user = User(
            email=DEMO_EMAIL,
            hashed_password=hash_password("demo-password"),
            full_name="Demo User",
        )
        db.add(user)
        db.flush()

        companies = [
            Company(owner_id=user.id, name="Acme Technologies",
                    location="Remote"),
            Company(owner_id=user.id, name="Globex",
                    location="Bengaluru"),
            Company(owner_id=user.id, name="Initech",
                    location="Remote"),
        ]
        db.add_all(companies)
        db.flush()

        today = date.today()
        journeys = [
            (companies[0], "Software Engineering Intern",
             [ApplicationStatus.SAVED, ApplicationStatus.APPLIED,
              ApplicationStatus.SCREENING, ApplicationStatus.INTERVIEW],
             today - timedelta(days=10)),
            (companies[1], "Backend Intern",
             [ApplicationStatus.SAVED, ApplicationStatus.APPLIED,
              ApplicationStatus.SCREENING],
             today - timedelta(days=5)),
            (companies[2], "Data Analytics Intern",
             [ApplicationStatus.SAVED, ApplicationStatus.APPLIED],
             today - timedelta(days=2)),
            (companies[0], "Frontend Intern",
             [ApplicationStatus.SAVED], None),
        ]
        applications = []
        for company, role, path, applied in journeys:
            application = Application(
                owner_id=user.id,
                company_id=company.id,
                role_title=role,
                status=path[-1],
                source="LinkedIn",
                applied_date=applied,
            )
            db.add(application)
            db.flush()
            applications.append(application)
            previous = None
            for stage in path:
                db.add(StatusEvent(
                    application_id=application.id,
                    old_status=previous,
                    new_status=stage,
                ))
                previous = stage

        db.add(Contact(
            owner_id=user.id,
            company_id=companies[0].id,
            name="Priya Sharma",
            role="Recruiter",
            email="priya@acme.example",
        ))
        db.add(Reminder(
            owner_id=user.id,
            application_id=applications[0].id,
            remind_at=datetime.now(timezone.utc) + timedelta(days=2),
            message="Prepare for the Acme interview",
        ))
        db.commit()
        print(f"Seeded demo user: {DEMO_EMAIL} / demo-password")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
