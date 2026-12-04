import uuid

from pydantic import BaseModel, Field


class AddressSuggestion(BaseModel):
    label: str
    address_line_1: str
    address_line_2: str | None = None
    city: str | None = None
    postal_code: str | None = None
    country_id: uuid.UUID | None = None
    province_id: uuid.UUID | None = None
    country_code: str | None = None
    province_code: str | None = None
    latitude: float | None = None
    longitude: float | None = None


class AddressAutocompleteResponse(BaseModel):
    query: str
    attribution: str = "© OpenStreetMap contributors"
    results: list[AddressSuggestion] = Field(default_factory=list)