# app/db/models/branch.py
from datetime import datetime, timezone
from typing import Any
import uuid

from sqlalchemy import Boolean, Integer, Sequence, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB
from app.db.base import Base


branch_seq = Sequence("branch_number_seq", start=1001, increment=1)

def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Branch(Base):
    """Branch reference table."""

    __tablename__ = "branches"

    # Branch identification and information
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, index=True
    )
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    branch_number: Mapped[int | None] = mapped_column(
        Integer,
        branch_seq,
        server_default=branch_seq.next_value(),
        unique=True,
        nullable=True,
        index=True,
    )
    address: Mapped[dict[str, Any] | None] = mapped_column(
            JSONB().with_variant(JSON(), "sqlite"), nullable=True
        )
    division_Name: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    latitude: Mapped[float | None] = mapped_column(nullable=True)
    longitude: Mapped[float | None] = mapped_column(nullable=True)
    phone: Mapped[str | None] = mapped_column(String, nullable=True)
    email: Mapped[str | None] = mapped_column(String, nullable=True)

    # Active status and timestamps
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[str] = mapped_column(
        String, default=_utc_now_iso, nullable=False
    )
    updated_at: Mapped[str] = mapped_column(
        String, default=_utc_now_iso, onupdate=_utc_now_iso, nullable=False
    )