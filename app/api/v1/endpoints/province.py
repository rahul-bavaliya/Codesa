import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.domains.province import service
from app.api.domains.province.schemas import ProvinceCreate, ProvinceRead, ProvinceUpdate
from app.db.deps import get_db
from app.db.models.province import Province

router = APIRouter(prefix="/provinces", tags=["provinces"])


@router.get("", response_model=list[ProvinceRead])
def get_provinces(
    country_id: uuid.UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[Province]:
    return service.list_provinces(db, country_id=country_id, is_active=is_active)


@router.get("/{province_id}", response_model=ProvinceRead)
def get_province(
    province_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Province:
    return service.get_province_or_404(db, province_id)


@router.post("", response_model=ProvinceRead, status_code=status.HTTP_201_CREATED)
def post_province(
    payload: ProvinceCreate,
    db: Session = Depends(get_db),
) -> Province:
    return service.create_province(db, payload)


@router.patch("/{province_id}", response_model=ProvinceRead)
def patch_province(
    province_id: uuid.UUID,
    payload: ProvinceUpdate,
    db: Session = Depends(get_db),
) -> Province:
    return service.update_province(db, province_id, payload)


@router.delete(
    "/{province_id}", response_model=ProvinceRead, status_code=status.HTTP_200_OK
)
def deactivate_province_endpoint(
    province_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Province:
    return service.deactivate_province(db, province_id)