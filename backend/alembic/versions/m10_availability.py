"""Retain transaction-bound staff availability intervals."""

import sqlalchemy as sa
from alembic import op

revision = "m10_availability"
down_revision = "m10_order_snapshots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "catalog_availability_intervals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("restaurant_id", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("item_name", sa.String(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("opening_cause", sa.String(), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True)),
        sa.Column("closing_cause", sa.String()),
        sa.ForeignKeyConstraint(
            ["restaurant_id", "organization_id"],
            ["restaurants.id", "restaurants.organization_id"],
            ondelete="CASCADE",
            name="fk_catalog_availability_branch",
        ),
        sa.CheckConstraint(
            "(closed_at IS NULL AND closing_cause IS NULL) OR "
            "(closed_at IS NOT NULL AND closed_at >= opened_at AND closing_cause IS NOT NULL)",
            name="ck_catalog_availability_close",
        ),
    )
    op.create_index(
        "uq_catalog_availability_open",
        "catalog_availability_intervals",
        ["restaurant_id", "item_id"],
        unique=True,
        postgresql_where=sa.text("closed_at IS NULL"),
    )


def downgrade() -> None:
    op.execute("LOCK TABLE catalog_availability_intervals IN ACCESS EXCLUSIVE MODE")
    op.execute(
        """DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM catalog_availability_intervals) THEN
                RAISE EXCEPTION 'Downgrade would discard staff availability history';
            END IF;
        END $$"""
    )
    op.drop_table("catalog_availability_intervals")
