###
# app/api/schemas/common/address.py
from pydantic import BaseModel, ConfigDict, Field


class AddressBase(BaseModel):
    address_line_1: str = Field(..., min_length=1, max_length=255)
    address_line_2: str | None = Field(default=None, max_length=255)
    city: str = Field(..., min_length=1, max_length=120)
    postal_code: str = Field(..., min_length=1, max_length=32)
    country_id: int
    province_id: int


class AddressCreate(AddressBase):
    pass


class AddressUpdate(BaseModel):
    address_line_1: str | None = Field(default=None, min_length=1, max_length=255)
    address_line_2: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, min_length=1, max_length=120)
    postal_code: str | None = Field(default=None, min_length=1, max_length=32)
    country_id: int | None = None
    province_id: int | None = None


class AddressRead(AddressBase):
    model_config = ConfigDict(from_attributes=True)

    id: int