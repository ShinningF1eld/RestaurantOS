"""Retain transaction-bound ingredient stockout intervals."""

import sqlalchemy as sa
from alembic import op

revision = "m10_stockouts"
down_revision = "m10_availability"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "inventory_stockout_intervals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("restaurant_id", sa.Integer(), nullable=False),
        sa.Column("ingredient_id", sa.Integer(), nullable=False),
        sa.Column("opening_origin", sa.String(), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True)),
        sa.Column("closing_cause", sa.String()),
        sa.ForeignKeyConstraint(
            ["restaurant_id", "organization_id"],
            ["restaurants.id", "restaurants.organization_id"],
            ondelete="CASCADE",
            name="fk_inventory_stockout_branch",
        ),
        sa.CheckConstraint(
            "opening_origin IN ('initial', 'restored', 'depleted', 'baseline')",
            name="ck_inventory_stockout_origin",
        ),
        sa.CheckConstraint(
            "(closed_at IS NULL AND closing_cause IS NULL) OR "
            "(closed_at IS NOT NULL AND closed_at >= opened_at AND closing_cause IS NOT NULL)",
            name="ck_inventory_stockout_close",
        ),
    )
    op.create_index(
        "uq_inventory_stockout_open",
        "inventory_stockout_intervals",
        ["restaurant_id", "ingredient_id"],
        unique=True,
        postgresql_where=sa.text("closed_at IS NULL"),
    )


def downgrade() -> None:
    op.execute("LOCK TABLE inventory_stockout_intervals IN ACCESS EXCLUSIVE MODE")
    op.execute(
        """DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM inventory_stockout_intervals) THEN
                RAISE EXCEPTION 'Downgrade would discard ingredient stockout history';
            END IF;
        END $$"""
    )
    op.drop_table("inventory_stockout_intervals")
