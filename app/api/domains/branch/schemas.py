# /app/api/domains/branch/schemas.py

import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.api.schemas.common.address import AddressCreate

class BranchBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    branch_number: int | None = Field(default=None, ge=1)
    address: AddressCreate | None = None
    division_Name: str = Field(..., min_length=3, max_length=120)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=255)
    is_active: bool = True

class BranchCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    address: AddressCreate | None = None
    division_Name: str = Field(..., min_length=3, max_length=120)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=255)
    is_active: bool = True


class BranchUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    address: AddressCreate | None = None
    division_Name: str | None = Field(default=None, min_length=3, max_length=120)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None


class BranchRead(BranchBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: str
    updated_at: str