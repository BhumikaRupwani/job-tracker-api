from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Contact, User
from app.routers.companies import get_owned_company
from app.schemas import ContactCreate, ContactResponse

router = APIRouter(tags=["contacts"])


@router.post(
    "/companies/{company_id}/contacts",
    response_model=ContactResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_contact(
    company_id: int,
    payload: ContactCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Contact:
    get_owned_company(db, current_user, company_id)
    contact = Contact(
        owner_id=current_user.id,
        company_id=company_id,
        **payload.model_dump(),
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


@router.get(
    "/companies/{company_id}/contacts",
    response_model=list[ContactResponse],
)
def list_contacts(
    company_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Contact]:
    get_owned_company(db, current_user, company_id)
    return list(
        db.scalars(
            select(Contact)
            .where(
                Contact.company_id == company_id,
                Contact.owner_id == current_user.id,
            )
            .order_by(Contact.name)
        )
    )


@router.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    contact = db.scalar(
        select(Contact).where(
            Contact.id == contact_id,
            Contact.owner_id == current_user.id,
        )
    )
    if contact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found",
        )
    db.delete(contact)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
