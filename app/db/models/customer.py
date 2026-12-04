from datetime import date, datetime, timezone
import uuid

from sqlalchemy import Boolean, CheckConstraint, Date, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column
from typing import Any
from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB
from app.db.base import Base


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Customer(Base):
    """Customer record supporting both business ('b') and individual ('i') accounts."""

    __tablename__ = "customers"
    __table_args__ = (
        CheckConstraint(
            "customer_type IN ('b', 'i')",
            name="ck_customers_customer_type_b_or_i",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, index=True
    )

    # 1–6: Store, type, business & contact info
    store_location: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    customer_type: Mapped[str] = mapped_column(String(1), nullable=False, index=True)
    business_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    company_name: Mapped[str | None] = mapped_column(String(200), nullable=True, index=True)
    contact_name: Mapped[str | None] = mapped_column(String(200), nullable=True, index=True)
    title: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # 7–8 + email: Phones & email
    primary_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    secondary_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)

   # 9–10: Addresses (JSONB)
    mailing_address: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB().with_variant(JSON(), "sqlite"), nullable=True
    )
    shipping_address: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB().with_variant(JSON(), "sqlite"), nullable=True
    )

    # 11–14: Status, identity/insurance, and expiry
    status_code: Mapped[str] = mapped_column(
        String(32), default="ACTIVE", nullable=False, index=True
    )
    sin_ssn: Mapped[str | None] = mapped_column(String(32), nullable=True)
    insurance_no: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    # 15–16: GST exemption & registration
    is_gst_exempt: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    gst_no: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # Notes
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Standard audit flags/timestamps
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[str] = mapped_column(
        String, default=_utc_now_iso, nullable=False
    )
    updated_at: Mapped[str] = mapped_column(
        String, default=_utc_now_iso, onupdate=_utc_now_iso, nullable=False
    )