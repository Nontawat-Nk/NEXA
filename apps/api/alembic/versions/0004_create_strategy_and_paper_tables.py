"""Create strategy signal and paper trading tables."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0004_create_strategy_and_paper_tables"
down_revision = "0003_create_feature_store_tables"
branch_labels = None
depends_on = None


TRADING_NUMERIC = sa.Numeric(precision=36, scale=18)
SCORE_NUMERIC = sa.Numeric(precision=16, scale=8)


def upgrade() -> None:
    op.create_table(
        "strategy_signals",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("strategy", sa.String(length=64), nullable=False),
        sa.Column("market_type", sa.String(length=16), nullable=False),
        sa.Column("interval", sa.String(length=16), nullable=False),
        sa.Column("signal_version", sa.String(length=16), nullable=False),
        sa.Column("as_of_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("regime", sa.String(length=32), nullable=False),
        sa.Column("direction", sa.String(length=8), nullable=False),
        sa.Column("confidence", SCORE_NUMERIC, nullable=False),
        sa.Column("entry_price", TRADING_NUMERIC, nullable=False),
        sa.Column("stop_price", TRADING_NUMERIC, nullable=False),
        sa.Column("risk_reward_ratio", SCORE_NUMERIC, nullable=False),
        sa.Column("reasons", sa.JSON(), nullable=False),
        sa.Column("targets", sa.JSON(), nullable=False),
        sa.Column("sizing_hint", sa.JSON(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_strategy_signals_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_strategy_signals")),
        sa.UniqueConstraint("strategy", "instrument_id", "interval", "as_of_time", "signal_version", name="uq_strategy_signals_strategy_instrument_interval_asof_version"),
    )
    op.create_index(
        "ix_strategy_signals_strategy_interval_asof",
        "strategy_signals",
        ["strategy", "interval", "as_of_time"],
        unique=False,
    )

    op.create_table(
        "paper_orders",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("signal_id", sa.BigInteger(), nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("strategy", sa.String(length=64), nullable=False),
        sa.Column("market_type", sa.String(length=16), nullable=False),
        sa.Column("interval", sa.String(length=16), nullable=False),
        sa.Column("side", sa.String(length=8), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("quantity", TRADING_NUMERIC, nullable=False),
        sa.Column("reference_price", TRADING_NUMERIC, nullable=False),
        sa.Column("fill_price", TRADING_NUMERIC, nullable=False),
        sa.Column("gross_notional", TRADING_NUMERIC, nullable=False),
        sa.Column("fee_paid", TRADING_NUMERIC, nullable=False),
        sa.Column("slippage_bps", SCORE_NUMERIC, nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("filled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["signal_id"], ["strategy_signals.id"], name=op.f("fk_paper_orders_signal_id_strategy_signals"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_paper_orders_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_paper_orders")),
        sa.UniqueConstraint("signal_id", name=op.f("uq_paper_orders_signal_id")),
    )
    op.create_index("ix_paper_orders_strategy_status", "paper_orders", ["strategy", "status"], unique=False)

    op.create_table(
        "paper_fills",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("order_id", sa.BigInteger(), nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("side", sa.String(length=8), nullable=False),
        sa.Column("quantity", TRADING_NUMERIC, nullable=False),
        sa.Column("fill_price", TRADING_NUMERIC, nullable=False),
        sa.Column("gross_notional", TRADING_NUMERIC, nullable=False),
        sa.Column("fee_paid", TRADING_NUMERIC, nullable=False),
        sa.Column("realized_pnl_delta", TRADING_NUMERIC, nullable=False),
        sa.Column("filled_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], ["paper_orders.id"], name=op.f("fk_paper_fills_order_id_paper_orders"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_paper_fills_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_paper_fills")),
    )
    op.create_index("ix_paper_fills_order_id_filled_at", "paper_fills", ["order_id", "filled_at"], unique=False)

    op.create_table(
        "paper_positions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("strategy", sa.String(length=64), nullable=False),
        sa.Column("market_type", sa.String(length=16), nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("interval", sa.String(length=16), nullable=False),
        sa.Column("quantity", TRADING_NUMERIC, nullable=False),
        sa.Column("average_entry_price", TRADING_NUMERIC, nullable=True),
        sa.Column("realized_pnl", TRADING_NUMERIC, nullable=False),
        sa.Column("fees_paid", TRADING_NUMERIC, nullable=False),
        sa.Column("last_fill_price", TRADING_NUMERIC, nullable=True),
        sa.Column("last_fill_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_paper_positions_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_paper_positions")),
        sa.UniqueConstraint("strategy", "instrument_id", "interval", name="uq_paper_positions_strategy_instrument_interval"),
    )
    op.create_index("ix_paper_positions_strategy_open_quantity", "paper_positions", ["strategy", "quantity"], unique=False)

    op.create_table(
        "trade_journal_entries",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("signal_id", sa.BigInteger(), nullable=False),
        sa.Column("order_id", sa.BigInteger(), nullable=False),
        sa.Column("fill_id", sa.BigInteger(), nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("strategy", sa.String(length=64), nullable=False),
        sa.Column("action", sa.String(length=16), nullable=False),
        sa.Column("direction", sa.String(length=8), nullable=False),
        sa.Column("quantity", TRADING_NUMERIC, nullable=False),
        sa.Column("fill_price", TRADING_NUMERIC, nullable=False),
        sa.Column("fee_paid", TRADING_NUMERIC, nullable=False),
        sa.Column("realized_pnl_delta", TRADING_NUMERIC, nullable=False),
        sa.Column("position_quantity_after", TRADING_NUMERIC, nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["signal_id"], ["strategy_signals.id"], name=op.f("fk_trade_journal_entries_signal_id_strategy_signals"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["order_id"], ["paper_orders.id"], name=op.f("fk_trade_journal_entries_order_id_paper_orders"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["fill_id"], ["paper_fills.id"], name=op.f("fk_trade_journal_entries_fill_id_paper_fills"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_trade_journal_entries_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trade_journal_entries")),
    )
    op.create_index("ix_trade_journal_entries_event_time", "trade_journal_entries", ["event_time"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_trade_journal_entries_event_time", table_name="trade_journal_entries")
    op.drop_table("trade_journal_entries")
    op.drop_index("ix_paper_positions_strategy_open_quantity", table_name="paper_positions")
    op.drop_table("paper_positions")
    op.drop_index("ix_paper_fills_order_id_filled_at", table_name="paper_fills")
    op.drop_table("paper_fills")
    op.drop_index("ix_paper_orders_strategy_status", table_name="paper_orders")
    op.drop_table("paper_orders")
    op.drop_index("ix_strategy_signals_strategy_interval_asof", table_name="strategy_signals")
    op.drop_table("strategy_signals")
