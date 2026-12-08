# /app/api/v1/endpoints/branch.py

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.domains.branch import service
from app.api.domains.branch.schemas import BranchCreate, BranchRead, BranchUpdate
from app.api.domains.country.schemas import CountryRead, CountryRead, CountryUpdate
from app.api.domains.country.schemas import CountryUpdate
from app.db.deps import get_db
from app.db.models.country import Country
from app.db.models.branch import Branch

router = APIRouter(prefix="/branches", tags=["branches"])


@router.get("", response_model=list[BranchRead])
def get_branches(
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[Branch]:
    return service.list_branches(db, is_active=is_active)


@router.get("/{branch_id}", response_model=BranchRead)
def get_branch(
    branch_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Branch:
    return service.get_branch_or_404(db, branch_id)


@router.post("", response_model=BranchRead, status_code=status.HTTP_201_CREATED)
def post_branch(
    payload: BranchCreate,
    db: Session = Depends(get_db),
) -> Branch:
    return service.create_branch(db, payload)


@router.patch("/{branch_id}", response_model=BranchRead)
def patch_branch(
    branch_id: uuid.UUID,
    payload: BranchUpdate,
    db: Session = Depends(get_db),
) -> Branch:
    return service.update_branch(db, branch_id, payload)


@router.delete("/{branch_id}", response_model=BranchRead, status_code=status.HTTP_200_OK)
def deactivate_branch_endpoint(
    branch_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Branch:
    return service.deactivate_branch(db, branch_id)