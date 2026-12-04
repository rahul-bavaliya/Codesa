import uuid

from pydantic import BaseModel, ConfigDict, Field


class CountryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    iso2_code: str = Field(..., min_length=2, max_length=2)
    iso3_code: str = Field(..., min_length=3, max_length=3)
    is_active: bool = True


class CountryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    iso2_code: str | None = Field(default=None, min_length=2, max_length=2)
    iso3_code: str | None = Field(default=None, min_length=3, max_length=3)
    is_active: bool | None = None


class CountryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    iso2_code: str
    iso3_code: str
    is_active: bool
    created_at: str
    updated_at: str