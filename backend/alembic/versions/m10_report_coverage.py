"""Record scoped Milestone 10 interval reporting coverage."""

import sqlalchemy as sa
from alembic import op

revision = "m10_report_coverage"
down_revision = "m10_stockouts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "analytics_report_coverage",
        sa.Column("restaurant_id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("operator", sa.String()),
        sa.ForeignKeyConstraint(
            ["restaurant_id", "organization_id"],
            ["restaurants.id", "restaurants.organization_id"],
            ondelete="CASCADE",
            name="fk_analytics_report_coverage_branch",
        ),
    )


def downgrade() -> None:
    op.execute("LOCK TABLE analytics_report_coverage IN ACCESS EXCLUSIVE MODE")
    op.execute(
        """DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM analytics_report_coverage) THEN
                RAISE EXCEPTION 'Downgrade would discard interval coverage provenance';
            END IF;
        END $$"""
    )
    op.drop_table("analytics_report_coverage")
