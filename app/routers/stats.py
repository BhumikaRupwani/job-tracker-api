from collections import Counter
from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Application, ApplicationStatus, StatusEvent, User
from app.schemas import FunnelStage, StatsFunnel, StatsOverview

router = APIRouter(prefix="/stats", tags=["stats"])

FUNNEL_STAGES = [
    ApplicationStatus.APPLIED,
    ApplicationStatus.SCREENING,
    ApplicationStatus.INTERVIEW,
    ApplicationStatus.OFFER,
]


def _reached_counts(db: Session, user: User) -> dict[ApplicationStatus, int]:
    """Distinct applications that ever reached each status.

    Computed from the status_events audit trail, so an application that
    was later rejected still counts towards the stages it reached.
    """
    rows = db.execute(
        select(
            StatusEvent.new_status,
            func.count(func.distinct(StatusEvent.application_id)),
        )
        .join(Application, StatusEvent.application_id == Application.id)
        .where(Application.owner_id == user.id)
        .group_by(StatusEvent.new_status)
    ).all()
    return {status: count for status, count in rows}


@router.get("/overview", response_model=StatsOverview)
def overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StatsOverview:
    by_status = {
        status.value: 0 for status in ApplicationStatus
    }
    for status, count in db.execute(
        select(Application.status, func.count())
        .where(Application.owner_id == current_user.id)
        .group_by(Application.status)
    ).all():
        by_status[status.value] = count
    total = sum(by_status.values())

    reached = _reached_counts(db, current_user)
    applied = reached.get(ApplicationStatus.APPLIED, 0)
    responded = sum(
        reached.get(stage, 0)
        for stage in (
            ApplicationStatus.SCREENING,
            ApplicationStatus.INTERVIEW,
            ApplicationStatus.OFFER,
        )
    )
    # An application counts once towards "responded" even if it passed
    # through several stages: count distinct applications instead.
    responded = db.scalar(
        select(func.count(func.distinct(StatusEvent.application_id)))
        .join(Application, StatusEvent.application_id == Application.id)
        .where(
            Application.owner_id == current_user.id,
            StatusEvent.new_status.in_(
                [
                    ApplicationStatus.SCREENING,
                    ApplicationStatus.INTERVIEW,
                    ApplicationStatus.OFFER,
                    ApplicationStatus.REJECTED,
                ]
            ),
        )
    ) or 0
    interviewed = reached.get(ApplicationStatus.INTERVIEW, 0)

    today = date.today()
    current_week_start = today - timedelta(days=today.weekday())
    week_starts = [
        current_week_start - timedelta(weeks=offset)
        for offset in (3, 2, 1, 0)
    ]
    applied_dates = db.scalars(
        select(Application.applied_date).where(
            Application.owner_id == current_user.id,
            Application.applied_date.is_not(None),
            Application.applied_date >= week_starts[0],
        )
    ).all()
    per_week = Counter(
        d - timedelta(days=d.weekday()) for d in applied_dates if d
    )
    applications_last_4_weeks = [
        {"week_start": start.isoformat(), "count": per_week.get(start, 0)}
        for start in week_starts
    ]

    return StatsOverview(
        total_applications=total,
        by_status=by_status,
        applications_last_4_weeks=applications_last_4_weeks,
        response_rate=round(responded / applied, 4) if applied else 0.0,
        interview_rate=(
            round(interviewed / applied, 4) if applied else 0.0
        ),
    )


@router.get("/funnel", response_model=StatsFunnel)
def funnel(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StatsFunnel:
    reached = _reached_counts(db, current_user)
    stages: list[FunnelStage] = []
    previous: int | None = None
    for stage in FUNNEL_STAGES:
        count = reached.get(stage, 0)
        conversion = (
            round(count / previous, 4)
            if previous
            else None
        )
        stages.append(
            FunnelStage(
                stage=stage.value,
                applications=count,
                conversion_from_previous=conversion,
            )
        )
        previous = count
    return StatsFunnel(stages=stages)
