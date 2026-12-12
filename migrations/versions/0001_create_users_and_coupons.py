"""create users and coupons

Revision ID: 0001
Revises:
Create Date: 2026-12-12
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("telegram_id", sa.BigInteger(), nullable=False, unique=True),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("timezone", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "coupons",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "owner_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("store", sa.String(200), nullable=False),
        sa.Column("code", sa.String(200)),
        sa.Column("title", sa.String(500)),
        sa.Column("value_kind", sa.String(10)),
        sa.Column("value_number", sa.Numeric(10, 2)),
        sa.Column("value_currency", sa.String(3)),
        sa.Column("expires_on", sa.Date()),
        sa.Column("conditions", sa.Text()),
        sa.Column("image_file_id", sa.String(300)),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint(
            "status IN ('active', 'used', 'expired', 'deleted')", name="ck_coupons_status"
        ),
        sa.CheckConstraint(
            "(value_kind IS NULL AND value_number IS NULL AND value_currency IS NULL)"
            " OR (value_kind = 'amount' AND value_number > 0 AND value_currency IS NOT NULL)"
            " OR (value_kind = 'percent' AND value_number > 0 AND value_number <= 100"
            " AND value_currency IS NULL)",
            name="ck_coupons_value",
        ),
    )
    op.create_index(
        "ix_coupons_owner_status_expiry", "coupons", ["owner_id", "status", "expires_on"]
    )


def downgrade() -> None:
    op.drop_index("ix_coupons_owner_status_expiry", table_name="coupons")
    op.drop_table("coupons")
    op.drop_table("users")
