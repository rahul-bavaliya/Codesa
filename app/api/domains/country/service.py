from datetime import datetime, timezone
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.domains.country.schemas import CountryCreate, CountryUpdate
from app.db.models.country import Country


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def list_countries(db: Session, is_active: bool | None = None) -> list[Country]:
    stmt = select(Country).order_by(Country.name.asc())
    if is_active is not None:
        stmt = stmt.where(Country.is_active == is_active)
    return list(db.scalars(stmt).all())


def get_country_or_404(db: Session, country_id: uuid.UUID) -> Country:
    country = db.get(Country, country_id)
    if country is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country '{country_id}' not found",
        )
    return country


def create_country(db: Session, payload: CountryCreate) -> Country:
    now = _utc_now_iso()
    country = Country(
        id=uuid.uuid4(),
        name=payload.name.strip(),
        iso2_code=payload.iso2_code.strip().upper(),
        iso3_code=payload.iso3_code.strip().upper(),
        is_active=payload.is_active,
        created_at=now,
        updated_at=now,
    )
    db.add(country)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Country with conflicting name, iso2_code, or iso3_code already exists",
        ) from exc
    return country


def update_country(
    db: Session,
    country_id: uuid.UUID,
    payload: CountryUpdate,
) -> Country:
    country = get_country_or_404(db, country_id)
    updates = payload.model_dump(exclude_unset=True)

    if "name" in updates and updates["name"] is not None:
        country.name = updates["name"].strip()
    if "iso2_code" in updates and updates["iso2_code"] is not None:
        country.iso2_code = updates["iso2_code"].strip().upper()
    if "iso3_code" in updates and updates["iso3_code"] is not None:
        country.iso3_code = updates["iso3_code"].strip().upper()
    if "is_active" in updates and updates["is_active"] is not None:
        country.is_active = updates["is_active"]

    country.updated_at = _utc_now_iso()
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Country with conflicting name, iso2_code, or iso3_code already exists",
        ) from exc
    return country


def deactivate_country(db: Session, country_id: uuid.UUID) -> Country:
    country = get_country_or_404(db, country_id)
    country.is_active = False
    country.updated_at = _utc_now_iso()
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to deactivate country due to conflicting state",
        ) from exc
    return country