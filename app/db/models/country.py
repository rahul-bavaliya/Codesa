# app/db/models/country.py
from datetime import datetime, timezone
import uuid

from sqlalchemy import Boolean, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Country(Base):
    """Country reference table."""

    __tablename__ = "countries"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, index=True
    )
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    iso2_code: Mapped[str] = mapped_column(String(2), unique=True, nullable=False)
    iso3_code: Mapped[str] = mapped_column(String(3), unique=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[str] = mapped_column(
        String, default=_utc_now_iso, nullable=False
    )
    updated_at: Mapped[str] = mapped_column(
        String, default=_utc_now_iso, onupdate=_utc_now_iso, nullable=False
    )