from datetime import datetime, timezone
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.domains.customer.schemas import CustomerCreate, CustomerUpdate
from app.db.models.customer import Customer


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def list_customers(
    db: Session,
    *,
    branch_number: int | None = None,
    customer_type: str | None = None,
    status_code: str | None = None,
    email: str | None = None,
    is_active: bool | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Customer]:
    stmt = select(Customer)

    if branch_number is not None:
        stmt = stmt.where(Customer.branch_number == branch_number)
    if customer_type is not None:
        stmt = stmt.where(Customer.customer_type == customer_type.strip().lower())
    if status_code is not None:
        stmt = stmt.where(Customer.status_code == status_code)
    if email is not None:
        stmt = stmt.where(Customer.email == email.strip().lower())
    if is_active is not None:
        stmt = stmt.where(Customer.is_active == is_active)

    stmt = stmt.offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def get_customer_or_404(db: Session, customer_id: uuid.UUID) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer '{customer_id}' not found.",
        )
    return customer


def create_customer(db: Session, payload: CustomerCreate) -> Customer:
    data = payload.model_dump(mode="json")
    now = _utc_now_iso()
    customer = Customer(
        **data,
        created_at=now,
        updated_at=now,
    )
    db.add(customer)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not create customer due to a database constraint violation.",
        ) from exc

    db.refresh(customer)
    return customer


def update_customer(
    db: Session,
    customer_id: uuid.UUID,
    payload: CustomerUpdate,
) -> Customer:
    customer = get_customer_or_404(db, customer_id)
    updates = payload.model_dump(exclude_unset=True, mode="json")

    for field, value in updates.items():
        setattr(customer, field, value)

    customer.updated_at = _utc_now_iso()

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not update customer due to a database constraint violation.",
        ) from exc

    db.refresh(customer)
    return customer


def delete_customer(db: Session, customer_id: uuid.UUID) -> Customer:
    customer = get_customer_or_404(db, customer_id)
    customer.is_active = False
    customer.updated_at = _utc_now_iso()
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to deactivate customer due to conflicting state",
        ) from exc
    return customer