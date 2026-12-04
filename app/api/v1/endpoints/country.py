import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.domains.country import service
from app.api.domains.country.schemas import CountryCreate, CountryRead, CountryUpdate
from app.db.deps import get_db
from app.db.models.country import Country

router = APIRouter(prefix="/countries", tags=["countries"])


@router.get("", response_model=list[CountryRead])
def get_countries(
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[Country]:
    return service.list_countries(db, is_active=is_active)


@router.get("/{country_id}", response_model=CountryRead)
def get_country(
    country_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Country:
    return service.get_country_or_404(db, country_id)


@router.post("", response_model=CountryRead, status_code=status.HTTP_201_CREATED)
def post_country(
    payload: CountryCreate,
    db: Session = Depends(get_db),
) -> Country:
    return service.create_country(db, payload)


@router.patch("/{country_id}", response_model=CountryRead)
def patch_country(
    country_id: uuid.UUID,
    payload: CountryUpdate,
    db: Session = Depends(get_db),
) -> Country:
    return service.update_country(db, country_id, payload)


@router.delete("/{country_id}", response_model=CountryRead, status_code=status.HTTP_200_OK)
def deactivate_country_endpoint(
    country_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Country:
    return service.deactivate_country(db, country_id)