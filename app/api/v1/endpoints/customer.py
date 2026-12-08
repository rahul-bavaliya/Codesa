import uuid
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.domains.customer import service
from app.api.domains.customer.schemas import (
    CustomerCreate,
    CustomerRead,
    CustomerUpdate,
)
from app.db.deps import get_db
from app.db.models.customer import Customer

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("", response_model=list[CustomerRead])
def get_customers(
    branch_number: int | None = Query(default=None, ge=1),
    customer_type: Literal["b", "i"] | None = Query(default=None),
    status_code: str | None = Query(default=None),
    email: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[Customer]:
    return service.list_customers(
        db,
        branch_number=branch_number,
        customer_type=customer_type,
        status_code=status_code,
        email=email,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Customer:
    return service.get_customer_or_404(db, customer_id)


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
def post_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
) -> Customer:
    return service.create_customer(db, payload)


@router.patch("/{customer_id}", response_model=CustomerRead)
def patch_customer(
    customer_id: uuid.UUID,
    payload: CustomerUpdate,
    db: Session = Depends(get_db),
) -> Customer:
    return service.update_customer(db, customer_id, payload)


@router.delete("/{customer_id}", response_model=CustomerRead, status_code=status.HTTP_200_OK)
def remove_customer(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Customer:
    return service.delete_customer(db, customer_id)