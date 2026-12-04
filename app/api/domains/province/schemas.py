import uuid

from pydantic import BaseModel, ConfigDict, Field


class ProvinceCreate(BaseModel):
    country_id: uuid.UUID
    name: str = Field(..., min_length=1, max_length=120)
    code: str = Field(..., min_length=1, max_length=10)
    is_active: bool = True


class ProvinceUpdate(BaseModel):
    country_id: uuid.UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=120)
    code: str | None = Field(default=None, min_length=1, max_length=10)
    is_active: bool | None = None


class ProvinceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    country_id: uuid.UUID
    name: str
    code: str
    is_active: bool
    created_at: str
    updated_at: str