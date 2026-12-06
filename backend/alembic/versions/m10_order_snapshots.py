"""Capture order line item and menu identities for management reports."""

import sqlalchemy as sa
from alembic import op

revision = "m10_order_snapshots"
down_revision = "d4e9f2a63b85"  # pragma: allowlist secret - public revision
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("order_items", sa.Column("item_snapshot_id", sa.Integer()))
    op.add_column("order_items", sa.Column("menu_snapshot_id", sa.Integer()))
    op.add_column("order_items", sa.Column("menu_snapshot_name", sa.String()))
    op.create_check_constraint(
        "ck_order_items_sales_snapshot_complete",
        "order_items",
        "num_nonnulls(item_snapshot_id, menu_snapshot_id, menu_snapshot_name) IN (0, 3)",
    )


def downgrade() -> None:
    op.execute("LOCK TABLE order_items IN ACCESS EXCLUSIVE MODE")
    op.execute(
        """DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM order_items WHERE item_snapshot_id IS NOT NULL) THEN
                RAISE EXCEPTION 'Downgrade would discard retained sales attribution';
            END IF;
        END $$"""
    )
    op.drop_constraint(
        "ck_order_items_sales_snapshot_complete", "order_items", type_="check"
    )
    op.drop_column("order_items", "menu_snapshot_name")
    op.drop_column("order_items", "menu_snapshot_id")
    op.drop_column("order_items", "item_snapshot_id")
