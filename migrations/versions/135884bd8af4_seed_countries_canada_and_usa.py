"""seed countries canada and usa

Revision ID: 135884bd8af4
Revises: b2a68dc9156e
Create Date: 2026-12-04 14:15:36.111851

"""
from datetime import datetime, timezone
from typing import Sequence, Union
import uuid

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '135884bd8af4'
down_revision: Union[str, Sequence[str], None] = 'b2a68dc9156e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def upgrade() -> None:
    now = _now_iso()
    rows = [
        {
            "id": uuid.uuid4(),
            "name": "Canada",
            "iso2_code": "CA",
            "iso3_code": "CAN",
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        },
        {
            "id": uuid.uuid4(),
            "name": "United States of America",
            "iso2_code": "US",
            "iso3_code": "USA",
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        },
    ]

    countries_table = sa.table(
        "countries",
        sa.column("id", sa.Uuid),
        sa.column("name", sa.String),
        sa.column("iso2_code", sa.String),
        sa.column("iso3_code", sa.String),
        sa.column("is_active", sa.Boolean),
        sa.column("created_at", sa.String),
        sa.column("updated_at", sa.String),
    )

    stmt = (
        postgresql.insert(countries_table)
        .values(rows)
        .on_conflict_do_nothing(index_elements=["name"])
    )
    op.execute(stmt)


def downgrade() -> None:
    op.execute(
        sa.text(
            "DELETE FROM countries WHERE name IN ('Canada', 'United States of America')"
        )
    )