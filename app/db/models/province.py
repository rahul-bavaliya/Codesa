###
# /app/db/models/province.py

from datetime import datetime, timezone
import uuid

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Province(Base):
    """Province or state reference table related to a country."""

    __tablename__ = "provinces"
    __table_args__ = (
        UniqueConstraint("country_id", "name", name="uq_provinces_country_name"),
        UniqueConstraint("country_id", "code", name="uq_provinces_country_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, index=True
    )
    country_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("countries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(10), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[str] = mapped_column(
        String, default=_utc_now_iso, nullable=False
    )
    updated_at: Mapped[str] = mapped_column(
        String, default=_utc_now_iso, onupdate=_utc_now_iso, nullable=False
    )

    country = relationship("Country", backref="provinces")