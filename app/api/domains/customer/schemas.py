from datetime import date
import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.api.schemas.common.address import AddressCreate


class CustomerBase(BaseModel):
    branch_number: int | None = Field(default=None, ge=1)
    customer_type: Literal["b", "i"]
    business_type: str | None = Field(default=None, max_length=120)
    company_name: str | None = Field(default=None, max_length=200)
    contact_name: str | None = Field(default=None, max_length=200)
    title: str | None = Field(default=None, max_length=100)
    primary_phone: str | None = Field(default=None, max_length=32)
    secondary_phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=255)
    mailing_address: AddressCreate | None = None
    shipping_address: AddressCreate | None = None
    status_code: str = Field(default="ACTIVE", min_length=1, max_length=32)
    sin_ssn: str | None = Field(default=None, max_length=32)
    insurance_no: str | None = Field(default=None, max_length=64)
    expiry_date: date | None = None
    is_gst_exempt: bool = False
    gst_no: str | None = Field(default=None, max_length=32)
    is_active: bool = True

    @field_validator("customer_type", mode="before")
    @classmethod
    def normalize_customer_type(cls, v: object) -> object:
        if isinstance(v, str):
            return v.strip().lower()
        return v


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    branch_number: int | None = Field(default=None, ge=1)
    customer_type: Literal["b", "i"] | None = None
    business_type: str | None = Field(default=None, max_length=120)
    company_name: str | None = Field(default=None, max_length=200)
    contact_name: str | None = Field(default=None, max_length=200)
    title: str | None = Field(default=None, max_length=100)
    primary_phone: str | None = Field(default=None, max_length=32)
    secondary_phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=255)
    mailing_address: AddressCreate | None = None
    shipping_address: AddressCreate | None = None
    status_code: str = Field(default="ACTIVE", min_length=1, max_length=32)
    sin_ssn: str | None = Field(default=None, max_length=32)
    insurance_no: str | None = Field(default=None, max_length=64)
    expiry_date: date | None = None
    is_gst_exempt: bool = False
    gst_no: str | None = Field(default=None, max_length=32)
    notes: str | None = None
    is_active: bool = True

    @field_validator("customer_type", mode="before")
    @classmethod
    def normalize_customer_type(cls, v: object) -> object:
        if isinstance(v, str):
            return v.strip().lower()
        return v


class CustomerRead(CustomerBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: str
    updated_at: str