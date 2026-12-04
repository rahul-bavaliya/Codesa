"""seed provinces for canada and usa

Revision ID: 66268522afdf
Revises: ce6e9579dbd2
Create Date: 2026-12-04 14:33:10.424138

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from datetime import datetime, timezone
from typing import Sequence, Union
import uuid
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '66268522afdf'
down_revision: Union[str, Sequence[str], None] = 'ce6e9579dbd2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


PROVINCES_BY_ISO2: dict[str, list[tuple[str, str]]] = {
    "CA": [
        ("Alberta", "AB"),
        ("British Columbia", "BC"),
        ("Manitoba", "MB"),
        ("New Brunswick", "NB"),
        ("Newfoundland and Labrador", "NL"),
        ("Northwest Territories", "NT"),
        ("Nova Scotia", "NS"),
        ("Nunavut", "NU"),
        ("Ontario", "ON"),
        ("Prince Edward Island", "PE"),
        ("Quebec", "QC"),
        ("Saskatchewan", "SK"),
        ("Yukon", "YT"),
    ],
    "US": [
        ("Alabama", "AL"),
        ("Alaska", "AK"),
        ("Arizona", "AZ"),
        ("Arkansas", "AR"),
        ("California", "CA"),
        ("Colorado", "CO"),
        ("Connecticut", "CT"),
        ("Delaware", "DE"),
        ("Florida", "FL"),
        ("Georgia", "GA"),
        ("Hawaii", "HI"),
        ("Idaho", "ID"),
        ("Illinois", "IL"),
        ("Indiana", "IN"),
        ("Iowa", "IA"),
        ("Kansas", "KS"),
        ("Kentucky", "KY"),
        ("Louisiana", "LA"),
        ("Maine", "ME"),
        ("Maryland", "MD"),
        ("Massachusetts", "MA"),
        ("Michigan", "MI"),
        ("Minnesota", "MN"),
        ("Mississippi", "MS"),
        ("Missouri", "MO"),
        ("Montana", "MT"),
        ("Nebraska", "NE"),
        ("Nevada", "NV"),
        ("New Hampshire", "NH"),
        ("New Jersey", "NJ"),
        ("New Mexico", "NM"),
        ("New York", "NY"),
        ("North Carolina", "NC"),
        ("North Dakota", "ND"),
        ("Ohio", "OH"),
        ("Oklahoma", "OK"),
        ("Oregon", "OR"),
        ("Pennsylvania", "PA"),
        ("Rhode Island", "RI"),
        ("South Carolina", "SC"),
        ("South Dakota", "SD"),
        ("Tennessee", "TN"),
        ("Texas", "TX"),
        ("Utah", "UT"),
        ("Vermont", "VT"),
        ("Virginia", "VA"),
        ("Washington", "WA"),
        ("West Virginia", "WV"),
        ("Wisconsin", "WI"),
        ("Wyoming", "WY"),
    ],
}


def upgrade() -> None:
    conn = op.get_bind()
    country_rows = conn.execute(
        sa.text("SELECT id, iso2_code FROM countries WHERE iso2_code IN ('CA', 'US')")
    ).fetchall()
    country_id_by_iso2 = {row.iso2_code: row.id for row in country_rows}

    now = _now_iso()
    seed_rows: list[dict[str, object]] = []

    for iso2, provinces in PROVINCES_BY_ISO2.items():
        country_id = country_id_by_iso2.get(iso2)
        if country_id is None:
            continue
        for name, code in provinces:
            seed_rows.append(
                {
                    "id": uuid.uuid4(),
                    "country_id": country_id,
                    "name": name,
                    "code": code,
                    "is_active": True,
                    "created_at": now,
                    "updated_at": now,
                }
            )

    if not seed_rows:
        return

    provinces_table = sa.table(
        "provinces",
        sa.column("id", sa.Uuid),
        sa.column("country_id", sa.Uuid),
        sa.column("name", sa.String),
        sa.column("code", sa.String),
        sa.column("is_active", sa.Boolean),
        sa.column("created_at", sa.String),
        sa.column("updated_at", sa.String),
    )

    stmt = (
        postgresql.insert(provinces_table)
        .values(seed_rows)
        .on_conflict_do_nothing(constraint="uq_provinces_country_name")
    )
    op.execute(stmt)


def downgrade() -> None:
    op.execute(
        sa.text(
            """
            DELETE FROM provinces
            WHERE (country_id, name) IN (
                SELECT c.id, p.name
                FROM countries c
                JOIN (VALUES
                    ('CA', 'Alberta'),
                    ('CA', 'British Columbia'),
                    ('CA', 'Manitoba'),
                    ('CA', 'New Brunswick'),
                    ('CA', 'Newfoundland and Labrador'),
                    ('CA', 'Northwest Territories'),
                    ('CA', 'Nova Scotia'),
                    ('CA', 'Nunavut'),
                    ('CA', 'Ontario'),
                    ('CA', 'Prince Edward Island'),
                    ('CA', 'Quebec'),
                    ('CA', 'Saskatchewan'),
                    ('CA', 'Yukon'),
                    ('US', 'Alabama'),
                    ('US', 'Alaska'),
                    ('US', 'Arizona'),
                    ('US', 'Arkansas'),
                    ('US', 'California'),
                    ('US', 'Colorado'),
                    ('US', 'Connecticut'),
                    ('US', 'Delaware'),
                    ('US', 'Florida'),
                    ('US', 'Georgia'),
                    ('US', 'Hawaii'),
                    ('US', 'Idaho'),
                    ('US', 'Illinois'),
                    ('US', 'Indiana'),
                    ('US', 'Iowa'),
                    ('US', 'Kansas'),
                    ('US', 'Kentucky'),
                    ('US', 'Louisiana'),
                    ('US', 'Maine'),
                    ('US', 'Maryland'),
                    ('US', 'Massachusetts'),
                    ('US', 'Michigan'),
                    ('US', 'Minnesota'),
                    ('US', 'Mississippi'),
                    ('US', 'Missouri'),
                    ('US', 'Montana'),
                    ('US', 'Nebraska'),
                    ('US', 'Nevada'),
                    ('US', 'New Hampshire'),
                    ('US', 'New Jersey'),
                    ('US', 'New Mexico'),
                    ('US', 'New York'),
                    ('US', 'North Carolina'),
                    ('US', 'North Dakota'),
                    ('US', 'Ohio'),
                    ('US', 'Oklahoma'),
                    ('US', 'Oregon'),
                    ('US', 'Pennsylvania'),
                    ('US', 'Rhode Island'),
                    ('US', 'South Carolina'),
                    ('US', 'South Dakota'),
                    ('US', 'Tennessee'),
                    ('US', 'Texas'),
                    ('US', 'Utah'),
                    ('US', 'Vermont'),
                    ('US', 'Virginia'),
                    ('US', 'Washington'),
                    ('US', 'West Virginia'),
                    ('US', 'Wisconsin'),
                    ('US', 'Wyoming')
                ) AS p(iso2, name) ON c.iso2_code = p.iso2
            )
            """
        )
    )