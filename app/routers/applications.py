from datetime import date
from enum import Enum

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Application, ApplicationStatus, Company, StatusEvent, User
from app.routers.companies import get_owned_company
from app.schemas import (
    ApplicationCreate,
    ApplicationPage,
    ApplicationResponse,
    ApplicationUpdate,
    StatusEventResponse,
    StatusUpdate,
)

router = APIRouter(prefix="/applications", tags=["applications"])

ALLOWED_TRANSITIONS: dict[ApplicationStatus, set[ApplicationStatus]] = {
    ApplicationStatus.SAVED: {
        ApplicationStatus.APPLIED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.APPLIED: {
        ApplicationStatus.SCREENING,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.SCREENING: {
        ApplicationStatus.INTERVIEW,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.INTERVIEW: {
        ApplicationStatus.OFFER,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.OFFER: {ApplicationStatus.WITHDRAWN},
    ApplicationStatus.REJECTED: {ApplicationStatus.SAVED},
    ApplicationStatus.WITHDRAWN: {ApplicationStatus.SAVED},
}


class ApplicationSort(str, Enum):
    NEWEST = "newest"
    OLDEST = "oldest"
    DEADLINE = "deadline"
    APPLIED_DATE = "applied_date"


def get_owned_application(
    db: Session, user: User, application_id: int
) -> Application:
    application = db.scalar(
        select(Application).where(
            Application.id == application_id,
            Application.owner_id == user.id,
        )
    )
    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found",
        )
    return application


def apply_status_change(
    db: Session, application: Application, new_status: ApplicationStatus
) -> None:
    """Validate a status transition and record it in the audit trail."""
    old_status = application.status
    if new_status == old_status:
        return
    if new_status not in ALLOWED_TRANSITIONS[old_status]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Cannot move an application from '{old_status.value}' "
                f"to '{new_status.value}'"
            ),
        )
    application.status = new_status
    db.add(
        StatusEvent(
            application_id=application.id,
            old_status=old_status,
            new_status=new_status,
        )
    )


@router.post(
    "",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_application(
    payload: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Application:
    # The company must exist and belong to the current user.
    get_owned_company(db, current_user, payload.company_id)
    application = Application(
        owner_id=current_user.id, **payload.model_dump()
    )
    db.add(application)
    db.flush()
    db.add(
        StatusEvent(
            application_id=application.id,
            old_status=None,
            new_status=application.status,
        )
    )
    db.commit()
    db.refresh(application)
    return application


@router.get("", response_model=ApplicationPage)
def list_applications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    status_filter: ApplicationStatus | None = Query(
        default=None, alias="status"
    ),
    company_id: int | None = None,
    source: str | None = None,
    applied_from: date | None = None,
    applied_to: date | None = None,
    search: str | None = Query(default=None, max_length=200),
    sort: ApplicationSort = ApplicationSort.NEWEST,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApplicationPage:
    query = (
        select(Application)
        .join(Company, Application.company_id == Company.id)
        .where(Application.owner_id == current_user.id)
    )
    if status_filter is not None:
        query = query.where(Application.status == status_filter)
    if company_id is not None:
        query = query.where(Application.company_id == company_id)
    if source is not None:
        query = query.where(Application.source == source)
    if applied_from is not None:
        query = query.where(Application.applied_date >= applied_from)
    if applied_to is not None:
        query = query.where(Application.applied_date <= applied_to)
    if search:
        pattern = f"%{search}%"
        query = query.where(
            or_(
                Application.role_title.ilike(pattern),
                Company.name.ilike(pattern),
            )
        )

    total = db.scalar(
        select(func.count()).select_from(query.subquery())
    ) or 0

    orderings = {
        ApplicationSort.NEWEST: Application.created_at.desc(),
        ApplicationSort.OLDEST: Application.created_at.asc(),
        ApplicationSort.DEADLINE: Application.deadline.asc().nulls_last(),
        ApplicationSort.APPLIED_DATE: (
            Application.applied_date.desc().nulls_last()
        ),
    }
    items = list(
        db.scalars(
            query.order_by(orderings[sort]).limit(limit).offset(offset)
        )
    )
    return ApplicationPage(
        items=items, total=total, limit=limit, offset=offset
    )


@router.get("/{application_id}", response_model=ApplicationResponse)
def get_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Application:
    return get_owned_application(db, current_user, application_id)


@router.patch("/{application_id}", response_model=ApplicationResponse)
def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Application:
    application = get_owned_application(db, current_user, application_id)
    updates = payload.model_dump(exclude_unset=True)
    if updates.get("company_id") is not None:
        get_owned_company(db, current_user, updates["company_id"])
    new_status = updates.pop("status", None)
    for field, value in updates.items():
        setattr(application, field, value)
    if new_status is not None:
        apply_status_change(db, application, new_status)
    db.commit()
    db.refresh(application)
    return application


@router.patch(
    "/{application_id}/status", response_model=ApplicationResponse
)
def update_application_status(
    application_id: int,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Application:
    application = get_owned_application(db, current_user, application_id)
    apply_status_change(db, application, payload.status)
    db.commit()
    db.refresh(application)
    return application


@router.get(
    "/{application_id}/history",
    response_model=list[StatusEventResponse],
)
def application_history(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[StatusEvent]:
    application = get_owned_application(db, current_user, application_id)
    return list(
        db.scalars(
            select(StatusEvent)
            .where(StatusEvent.application_id == application.id)
            .order_by(StatusEvent.changed_at, StatusEvent.id)
        )
    )


@router.delete(
    "/{application_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    application = get_owned_application(db, current_user, application_id)
    db.delete(application)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
