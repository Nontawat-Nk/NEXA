"""Create feature store and regime state tables."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0003_create_feature_store_tables"
down_revision = "0002_create_market_data_tables"
branch_labels = None
depends_on = None


FEATURE_NUMERIC = sa.Numeric(precision=24, scale=10)
SCORE_NUMERIC = sa.Numeric(precision=16, scale=8)


def upgrade() -> None:
    op.create_table(
        "feature_snapshots",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("interval", sa.String(length=16), nullable=False),
        sa.Column("feature_version", sa.String(length=16), nullable=False),
        sa.Column("as_of_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_bar_open_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_bar_close_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("close_price", FEATURE_NUMERIC, nullable=False),
        sa.Column("trend_sma_20_gap_bps", FEATURE_NUMERIC, nullable=True),
        sa.Column("trend_sma_50_gap_bps", FEATURE_NUMERIC, nullable=True),
        sa.Column("trend_ema_21_slope_bps", FEATURE_NUMERIC, nullable=True),
        sa.Column("momentum_return_1_bps", FEATURE_NUMERIC, nullable=True),
        sa.Column("momentum_return_5_bps", FEATURE_NUMERIC, nullable=True),
        sa.Column("momentum_return_20_bps", FEATURE_NUMERIC, nullable=True),
        sa.Column("momentum_rsi_14", FEATURE_NUMERIC, nullable=True),
        sa.Column("volatility_realized_20", FEATURE_NUMERIC, nullable=True),
        sa.Column("volatility_atr_14_bps", FEATURE_NUMERIC, nullable=True),
        sa.Column("volatility_range_20_bps", FEATURE_NUMERIC, nullable=True),
        sa.Column("micro_spread_bps", FEATURE_NUMERIC, nullable=True),
        sa.Column("micro_orderbook_imbalance_top5", FEATURE_NUMERIC, nullable=True),
        sa.Column("micro_trade_imbalance_50", FEATURE_NUMERIC, nullable=True),
        sa.Column("derivatives_funding_rate", FEATURE_NUMERIC, nullable=True),
        sa.Column("derivatives_open_interest_change_1_pct", FEATURE_NUMERIC, nullable=True),
        sa.Column("derivatives_open_interest_value", FEATURE_NUMERIC, nullable=True),
        sa.Column("flow_taker_buy_ratio_20", FEATURE_NUMERIC, nullable=True),
        sa.Column("input_bar_count", sa.Integer(), nullable=False),
        sa.Column("input_trade_count", sa.Integer(), nullable=False),
        sa.Column("input_orderbook_levels", sa.Integer(), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_feature_snapshots_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_feature_snapshots")),
        sa.UniqueConstraint(
            "instrument_id",
            "interval",
            "as_of_time",
            "feature_version",
            name="uq_feature_snapshots_instrument_interval_asof_version",
        ),
    )
    op.create_index(
        "ix_feature_snapshots_instrument_interval_asof",
        "feature_snapshots",
        ["instrument_id", "interval", "as_of_time"],
        unique=False,
    )

    op.create_table(
        "regime_states",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("interval", sa.String(length=16), nullable=False),
        sa.Column("feature_version", sa.String(length=16), nullable=False),
        sa.Column("as_of_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("regime", sa.String(length=32), nullable=False),
        sa.Column("confidence", SCORE_NUMERIC, nullable=False),
        sa.Column("trend_score", SCORE_NUMERIC, nullable=False),
        sa.Column("momentum_score", SCORE_NUMERIC, nullable=False),
        sa.Column("volatility_score", SCORE_NUMERIC, nullable=False),
        sa.Column("breadth_score", SCORE_NUMERIC, nullable=False),
        sa.Column("leverage_score", SCORE_NUMERIC, nullable=False),
        sa.Column("liquidity_score", SCORE_NUMERIC, nullable=False),
        sa.Column("instrument_count", sa.Integer(), nullable=False),
        sa.Column("leader_symbol", sa.String(length=32), nullable=False),
        sa.Column("reason_bundle", sa.JSON(), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_regime_states")),
        sa.UniqueConstraint("interval", "as_of_time", "feature_version", name="uq_regime_states_interval_asof_version"),
    )
    op.create_index(
        "ix_regime_states_interval_asof",
        "regime_states",
        ["interval", "as_of_time"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_regime_states_interval_asof", table_name="regime_states")
    op.drop_table("regime_states")
    op.drop_index("ix_feature_snapshots_instrument_interval_asof", table_name="feature_snapshots")
    op.drop_table("feature_snapshots")
