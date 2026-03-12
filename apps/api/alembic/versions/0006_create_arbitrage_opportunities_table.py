"""Create arbitrage opportunities table."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0006_create_arbitrage_opportunities_table"
down_revision = "0005_create_risk_events_table"
branch_labels = None
depends_on = None


ARBITRAGE_NUMERIC = sa.Numeric(precision=24, scale=10)
TRADING_NUMERIC = sa.Numeric(precision=36, scale=18)


def upgrade() -> None:
    op.create_table(
        "arbitrage_opportunities",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("opportunity_key", sa.String(length=255), nullable=False),
        sa.Column("opportunity_type", sa.String(length=64), nullable=False),
        sa.Column("symbol", sa.String(length=64), nullable=True),
        sa.Column("path", sa.String(length=255), nullable=False),
        sa.Column("direction", sa.String(length=64), nullable=False),
        sa.Column("primary_exchange", sa.String(length=64), nullable=False),
        sa.Column("secondary_exchange", sa.String(length=64), nullable=True),
        sa.Column("execution_mode", sa.String(length=32), nullable=False),
        sa.Column("feasible", sa.Boolean(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("as_of_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("gross_edge_bps", ARBITRAGE_NUMERIC, nullable=False),
        sa.Column("net_edge_bps", ARBITRAGE_NUMERIC, nullable=False),
        sa.Column("fee_bps", ARBITRAGE_NUMERIC, nullable=False),
        sa.Column("slippage_bps", ARBITRAGE_NUMERIC, nullable=False),
        sa.Column("funding_edge_bps", ARBITRAGE_NUMERIC, nullable=False),
        sa.Column("estimated_profit_quote", TRADING_NUMERIC, nullable=False),
        sa.Column("reference_notional", TRADING_NUMERIC, nullable=False),
        sa.Column("reasons", sa.JSON(), nullable=False),
        sa.Column("legs", sa.JSON(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_arbitrage_opportunities")),
        sa.UniqueConstraint("opportunity_key", name="uq_arbitrage_opportunities_opportunity_key"),
    )
    op.create_index("ix_arbitrage_opportunities_rank", "arbitrage_opportunities", ["rank"], unique=False)
    op.create_index(
        "ix_arbitrage_opportunities_type_net_edge",
        "arbitrage_opportunities",
        ["opportunity_type", "net_edge_bps"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_arbitrage_opportunities_type_net_edge", table_name="arbitrage_opportunities")
    op.drop_index("ix_arbitrage_opportunities_rank", table_name="arbitrage_opportunities")
    op.drop_table("arbitrage_opportunities")
