import logging
from typing import Any
import uuid

from fastapi import HTTPException, status
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas.common.address import AddressRead
from app.core.config.config import get_settings
from app.db.models.country import Country
from app.db.models.province import Province

logger = logging.getLogger(__name__)


def _resolve_country_and_province(
    db: Session,
    country_code: str | None,
    state_name: str | None,
) -> tuple[uuid.UUID | None, uuid.UUID | None, str | None, str | None]:
    if not country_code or not state_name:
        return None, None, country_code.upper() if country_code else None, None

    normalized_cc = country_code.strip().upper()
    country = db.scalar(select(Country).where(Country.iso2_code == normalized_cc))
    if country is None:
        return None, None, normalized_cc, None

    normalized_state = state_name.strip().lower()
    provinces = list(
        db.scalars(select(Province).where(Province.country_id == country.id)).all()
    )
    for prov in provinces:
        if (
            prov.name.strip().lower() == normalized_state
            or prov.code.strip().lower() == normalized_state
        ):
            return country.id, prov.id, country.iso2_code, prov.code

    return country.id, None, country.iso2_code, None


def _format_address_line_1(props: dict[str, Any]) -> str | None:
    housenumber = (props.get("housenumber") or "").strip()
    street = (props.get("street") or props.get("name") or "").strip()
    if housenumber and street:
        return f"{housenumber} {street}"
    return street or None


async def autocomplete_address(
    db: Session,
    *,
    q: str,
    limit: int = 5,
    lang: str = "en",
    lat: float | None = None,
    lon: float | None = None,
    country_code: str | None = None,
) -> list[AddressRead]:
    settings = get_settings()
    params: dict[str, Any] = {
        "q": q.strip(),
        "limit": limit,
        "lang": lang,
    }

    if lat is not None and lon is not None:
        params["lat"] = lat
        params["lon"] = lon
    elif (
        getattr(settings, "photon_default_lat", None) is not None
        and getattr(settings, "photon_default_lon", None) is not None
    ):
        params["lat"] = settings.photon_default_lat
        params["lon"] = settings.photon_default_lon

    if country_code:
        params["countrycode"] = country_code.strip().upper()

    base_url = getattr(settings, "photon_base_url", "https://photon.komoot.io").rstrip(
        "/"
    )
    timeout_seconds = float(getattr(settings, "photon_timeout_seconds", 10.0))
    headers = {
        "User-Agent": f"{settings.app_name}/{settings.app_version}",
        "Accept": "application/json",
    }

    try:
        async with httpx.AsyncClient(
            timeout=timeout_seconds,
            headers=headers,
        ) as client:
            response = await client.get(f"{base_url}/api", params=params)
            response.raise_for_status()
            payload = response.json()
    except httpx.HTTPStatusError as exc:
        logger.warning(
            "photon_http_error status_code=%s detail=%s",
            exc.response.status_code,
            exc.response.text[:300],
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Address autofill provider returned status {exc.response.status_code}.",
        ) from exc
    except httpx.HTTPError as exc:
        logger.warning(
            "photon_request_error error_type=%s detail=%s",
            type(exc).__name__,
            str(exc),
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Address autofill provider is currently unavailable.",
        ) from exc

    addresses: list[AddressRead] = []
    for feature in payload.get("features", []):
        props: dict[str, Any] = feature.get("properties") or {}

        line1 = _format_address_line_1(props)
        city = (
            props.get("city") or props.get("town") or props.get("village") or ""
        ).strip()
        postal_code = (props.get("postcode") or "").strip()

        if not line1 or not city or not postal_code:
            continue

        country_id, province_id, resolved_cc, resolved_pc = _resolve_country_and_province(
            db,
            props.get("countrycode"),
            props.get("state"),
        )
        if country_id is None or province_id is None:
            continue

        addresses.append(
            AddressRead(
                address_line_1=line1,
                address_line_2=None,
                city=city,
                postal_code=postal_code,
                country_id=country_id,
                province_id=province_id,
                country_code=resolved_cc,
                province_code=resolved_pc,
            )
        )

    return addresses