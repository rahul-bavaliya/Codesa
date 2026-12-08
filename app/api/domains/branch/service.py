# /app/api/domains/branch/service.py

from datetime import datetime, timezone
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.domains.branch.schemas import BranchCreate, BranchUpdate
from app.db.models.branch import Branch



def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def list_branches(db: Session, is_active: bool | None = None) -> list[Branch]:
    stmt = select(Branch).order_by(Branch.name.asc())
    if is_active is not None:
        stmt = stmt.where(Branch.is_active == is_active)
    return list(db.scalars(stmt).all())


def get_branch_or_404(db: Session, branch_id: uuid.UUID) -> Branch:
    branch = db.get(Branch, branch_id)
    if branch is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Branch '{branch_id}' not found",
        )
    return branch


def create_branch(db: Session, payload: BranchCreate) -> Branch:
    data = payload.model_dump(mode="json")
    now = _utc_now_iso()
    branch = Branch(
            **data,
            created_at=now,
            updated_at=now,
        )
    db.add(branch)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Branch with conflicting name, number already exists",
        ) from exc
    return branch


def update_branch(
    db: Session,
    branch_id: uuid.UUID,
    payload: BranchUpdate,
) -> Branch:
    branch = get_branch_or_404(db, branch_id)
    updates = payload.model_dump(exclude_unset=True)

    if "name" in updates and updates["name"] is not None:
        branch.name = updates["name"].strip()
    if "division_Name" in updates and updates["division_Name"] is not None:
        branch.division_Name = str(updates["division_Name"].strip()) if str(updates["division_Name"]) else None
    if "latitude" in updates and updates["latitude"] is not None:
        branch.latitude = updates["latitude"]
    if "longitude" in updates and updates["longitude"] is not None:
        branch.longitude = updates["longitude"]
    if "phone" in updates and updates["phone"] is not None:
        branch.phone = updates["phone"].strip() if updates["phone"] else None
    if "email" in updates and updates["email"] is not None:
        branch.email = updates["email"].strip() if updates["email"] else None
    if "is_active" in updates and updates["is_active"] is not None:
        branch.is_active = updates["is_active"]

    branch.updated_at = _utc_now_iso()
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Branch with conflicting name, number already exists",
        ) from exc
    return branch


def deactivate_branch(db: Session, branch_id: uuid.UUID) -> Branch:
    branch = get_branch_or_404(db, branch_id)
    branch.is_active = False
    branch.updated_at = _utc_now_iso()
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to deactivate branch due to conflicting state",
        ) from exc
    return branch