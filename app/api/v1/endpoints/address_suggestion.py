from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.domains.address_suggestion import service
from app.api.schemas.common.address import AddressRead
from app.db.deps import get_db

router = APIRouter(prefix="/addresses", tags=["addresses"])


@router.get("/autocomplete", response_model=list[AddressRead])
async def get_address_autocomplete(
    q: str = Query(..., min_length=3, max_length=255),
    limit: int = Query(default=5, ge=1, le=20),
    lang: str = Query(default="en", min_length=2, max_length=5),
    lat: float | None = Query(default=None, ge=-90.0, le=90.0),
    lon: float | None = Query(default=None, ge=-180.0, le=180.0),
    country_code: str | None = Query(default=None, min_length=2, max_length=2),
    db: Session = Depends(get_db),
) -> list[AddressRead]:
    return await service.autocomplete_address(
        db,
        q=q,
        limit=limit,
        lang=lang,
        lat=lat,
        lon=lon,
        country_code=country_code,
    )