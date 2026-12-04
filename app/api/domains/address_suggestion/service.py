import logging
from typing import Any
import uuid

from fastapi import HTTPException, status
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.domains.address_suggestion.schemas import (
    AddressAutocompleteResponse,
    AddressSuggestion,
)
from app.core.config.config import get_settings
from app.db.models.country import Country
from app.db.models.province import Province

logger = logging.getLogger(__name__)


def _resolve_country_and_province(
    db: Session,
    country_code: str | None,
    state_name: str | None,
) -> tuple[uuid.UUID | None, uuid.UUID | None, str | None, str | None]:
    country_id: uuid.UUID | None = None
    province_id: uuid.UUID | None = None
    resolved_country_code: str | None = country_code.upper() if country_code else None
    resolved_province_code: str | None = None

    if resolved_country_code:
        country = db.scalar(
            select(Country).where(Country.iso2_code == resolved_country_code)
        )
        if country is not None:
            country_id = country.id
            resolved_country_code = country.iso2_code

            if state_name:
                normalized_state = state_name.strip().lower()
                provinces = list(
                    db.scalars(
                        select(Province).where(Province.country_id == country.id)
                    ).all()
                )
                for prov in provinces:
                    if (
                        prov.name.strip().lower() == normalized_state
                        or prov.code.strip().lower() == normalized_state
                    ):
                        province_id = prov.id
                        resolved_province_code = prov.code
                        break

    return country_id, province_id, resolved_country_code, resolved_province_code


def _format_address_line_1(props: dict[str, Any]) -> str:
    housenumber = (props.get("housenumber") or "").strip()
    street = (props.get("street") or props.get("name") or "").strip()
    if housenumber and street:
        return f"{housenumber} {street}"
    return street or housenumber or ""


def _build_label(props: dict[str, Any], line1: str) -> str:
    parts = [
        line1,
        props.get("city") or props.get("town") or props.get("village"),
        props.get("state"),
        props.get("postcode"),
        props.get("country"),
    ]
    return ", ".join(str(p).strip() for p in parts if p and str(p).strip())

async def autocomplete_address(
    *,
    q: str,
    limit: int = 5,
    lang: str = "en",
    lat: float | None = None,
    lon: float | None = None,
    country_code: str | None = None,
) -> dict[str, Any]:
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

    suggestions: list[dict[str, Any]] = []
    for feature in payload.get("features", []):
        props: dict[str, Any] = feature.get("properties") or {}
        coords: list[Any] = (feature.get("geometry") or {}).get("coordinates") or []

        parts = [
            props.get("housenumber"),
            props.get("street") or props.get("name"),
            props.get("city") or props.get("town") or props.get("village"),
            props.get("state"),
            props.get("postcode"),
            props.get("country"),
        ]
        label = ", ".join(str(p).strip() for p in parts if p and str(p).strip())

        suggestions.append(
            {
                "label": label,
                "housenumber": props.get("housenumber"),
                "street": props.get("street") or props.get("name"),
                "city": props.get("city") or props.get("town") or props.get("village"),
                "state": props.get("state"),
                "postcode": props.get("postcode"),
                "country": props.get("country"),
                "country_code": props.get("countrycode"),
                "longitude": float(coords[0]) if len(coords) >= 2 else None,
                "latitude": float(coords[1]) if len(coords) >= 2 else None,
            }
        )

    return {
        "query": q.strip(),
        "attribution": "© OpenStreetMap contributors",
        "results": suggestions,
    }