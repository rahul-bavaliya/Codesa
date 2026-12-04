from datetime import datetime, timezone
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.domains.country.service import get_country_or_404
from app.api.domains.province.schemas import ProvinceCreate, ProvinceUpdate
from app.db.models.province import Province


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def list_provinces(
    db: Session,
    country_id: uuid.UUID | None = None,
    is_active: bool | None = None,
) -> list[Province]:
    stmt = select(Province).order_by(Province.name.asc())
    if country_id is not None:
        stmt = stmt.where(Province.country_id == country_id)
    if is_active is not None:
        stmt = stmt.where(Province.is_active == is_active)
    return list(db.scalars(stmt).all())


def get_province_or_404(db: Session, province_id: uuid.UUID) -> Province:
    province = db.get(Province, province_id)
    if province is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Province '{province_id}' not found",
        )
    return province


def create_province(db: Session, payload: ProvinceCreate) -> Province:
    get_country_or_404(db, payload.country_id)
    now = _utc_now_iso()
    province = Province(
        id=uuid.uuid4(),
        country_id=payload.country_id,
        name=payload.name.strip(),
        code=payload.code.strip().upper(),
        is_active=payload.is_active,
        created_at=now,
        updated_at=now,
    )
    db.add(province)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Province with conflicting name or code already exists for this country",
        ) from exc
    return province


def update_province(
    db: Session,
    province_id: uuid.UUID,
    payload: ProvinceUpdate,
) -> Province:
    province = get_province_or_404(db, province_id)
    updates = payload.model_dump(exclude_unset=True)

    if "country_id" in updates and updates["country_id"] is not None:
        get_country_or_404(db, updates["country_id"])
        province.country_id = updates["country_id"]
    if "name" in updates and updates["name"] is not None:
        province.name = updates["name"].strip()
    if "code" in updates and updates["code"] is not None:
        province.code = updates["code"].strip().upper()
    if "is_active" in updates and updates["is_active"] is not None:
        province.is_active = updates["is_active"]

    province.updated_at = _utc_now_iso()
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Province with conflicting name or code already exists for this country",
        ) from exc
    return province


def deactivate_province(db: Session, province_id: uuid.UUID) -> Province:
    province = get_province_or_404(db, province_id)
    province.is_active = False
    province.updated_at = _utc_now_iso()
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to deactivate province due to conflicting state",
        ) from exc
    return province