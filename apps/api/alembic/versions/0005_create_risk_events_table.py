"""Create risk events table."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0005_create_risk_events_table"
down_revision = "0004_create_strategy_and_paper_tables"
branch_labels = None
depends_on = None


RISK_NUMERIC = sa.Numeric(precision=24, scale=10)
TRADING_NUMERIC = sa.Numeric(precision=36, scale=18)


def upgrade() -> None:
    op.create_table(
        "risk_events",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("signal_id", sa.BigInteger(), nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("strategy", sa.String(length=64), nullable=False),
        sa.Column("market_type", sa.String(length=16), nullable=False),
        sa.Column("interval", sa.String(length=16), nullable=False),
        sa.Column("decision", sa.String(length=16), nullable=False),
        sa.Column("requested_notional_fraction", RISK_NUMERIC, nullable=False),
        sa.Column("approved_notional_fraction", RISK_NUMERIC, nullable=False),
        sa.Column("requested_quantity", TRADING_NUMERIC, nullable=False),
        sa.Column("approved_quantity", TRADING_NUMERIC, nullable=False),
        sa.Column("gross_exposure_after", RISK_NUMERIC, nullable=False),
        sa.Column("symbol_exposure_after", RISK_NUMERIC, nullable=False),
        sa.Column("strategy_exposure_after", RISK_NUMERIC, nullable=False),
        sa.Column("correlation_bucket", sa.String(length=64), nullable=False),
        sa.Column("correlation_exposure_after", RISK_NUMERIC, nullable=False),
        sa.Column("reasons", sa.JSON(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["signal_id"], ["strategy_signals.id"], name=op.f("fk_risk_events_signal_id_strategy_signals"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_risk_events_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_risk_events")),
        sa.UniqueConstraint("signal_id", name="uq_risk_events_signal_id"),
    )
    op.create_index("ix_risk_events_decision_event_time", "risk_events", ["decision", "event_time"], unique=False)
    op.create_index("ix_risk_events_strategy_event_time", "risk_events", ["strategy", "event_time"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_risk_events_strategy_event_time", table_name="risk_events")
    op.drop_index("ix_risk_events_decision_event_time", table_name="risk_events")
    op.drop_table("risk_events")
