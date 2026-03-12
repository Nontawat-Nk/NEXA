"""Create normalized market data tables."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0002_create_market_data_tables"
down_revision = "0001_create_service_runtime_state"
branch_labels = None
depends_on = None


PRICE_NUMERIC = sa.Numeric(precision=36, scale=18)


def upgrade() -> None:
    op.create_table(
        "exchanges",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_exchanges")),
        sa.UniqueConstraint("code", name=op.f("uq_exchanges_code")),
    )
    op.create_index(op.f("ix_exchanges_code"), "exchanges", ["code"], unique=True)

    op.create_table(
        "market_instruments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("exchange_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("base_asset", sa.String(length=32), nullable=False),
        sa.Column("quote_asset", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("contract_type", sa.String(length=32), nullable=True),
        sa.Column("price_precision", sa.Integer(), nullable=False),
        sa.Column("quantity_precision", sa.Integer(), nullable=False),
        sa.Column("tick_size", PRICE_NUMERIC, nullable=True),
        sa.Column("step_size", PRICE_NUMERIC, nullable=True),
        sa.Column("onboard_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["exchange_id"], ["exchanges.id"], name=op.f("fk_market_instruments_exchange_id_exchanges"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_market_instruments")),
        sa.UniqueConstraint("exchange_id", "symbol", name="uq_market_instruments_exchange_id_symbol"),
    )
    op.create_index(
        "ix_market_instruments_exchange_id_status",
        "market_instruments",
        ["exchange_id", "status"],
        unique=False,
    )

    op.create_table(
        "ohlcv_bars",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("interval", sa.String(length=16), nullable=False),
        sa.Column("open_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("close_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open_price", PRICE_NUMERIC, nullable=False),
        sa.Column("high_price", PRICE_NUMERIC, nullable=False),
        sa.Column("low_price", PRICE_NUMERIC, nullable=False),
        sa.Column("close_price", PRICE_NUMERIC, nullable=False),
        sa.Column("volume", PRICE_NUMERIC, nullable=False),
        sa.Column("quote_volume", PRICE_NUMERIC, nullable=False),
        sa.Column("trade_count", sa.Integer(), nullable=False),
        sa.Column("taker_buy_base_volume", PRICE_NUMERIC, nullable=False),
        sa.Column("taker_buy_quote_volume", PRICE_NUMERIC, nullable=False),
        sa.Column("is_closed", sa.Boolean(), nullable=False),
        sa.Column("source_event_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_ohlcv_bars_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ohlcv_bars")),
        sa.UniqueConstraint("instrument_id", "interval", "open_time", name="uq_ohlcv_bars_instrument_id_interval_open_time"),
    )
    op.create_index(
        "ix_ohlcv_bars_instrument_id_interval_open_time",
        "ohlcv_bars",
        ["instrument_id", "interval", "open_time"],
        unique=False,
    )

    op.create_table(
        "market_trades",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("trade_id", sa.BigInteger(), nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("trade_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("price", PRICE_NUMERIC, nullable=False),
        sa.Column("quantity", PRICE_NUMERIC, nullable=False),
        sa.Column("quote_quantity", PRICE_NUMERIC, nullable=False),
        sa.Column("is_buyer_maker", sa.Boolean(), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_market_trades_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_market_trades")),
        sa.UniqueConstraint("instrument_id", "trade_id", name="uq_market_trades_instrument_id_trade_id"),
    )
    op.create_index(
        "ix_market_trades_instrument_id_trade_time",
        "market_trades",
        ["instrument_id", "trade_time"],
        unique=False,
    )

    op.create_table(
        "order_book_snapshots",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("transaction_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("first_update_id", sa.BigInteger(), nullable=False),
        sa.Column("final_update_id", sa.BigInteger(), nullable=False),
        sa.Column("previous_final_update_id", sa.BigInteger(), nullable=True),
        sa.Column("best_bid_price", PRICE_NUMERIC, nullable=True),
        sa.Column("best_bid_quantity", PRICE_NUMERIC, nullable=True),
        sa.Column("best_ask_price", PRICE_NUMERIC, nullable=True),
        sa.Column("best_ask_quantity", PRICE_NUMERIC, nullable=True),
        sa.Column("spread", PRICE_NUMERIC, nullable=True),
        sa.Column("depth_levels", sa.Integer(), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_order_book_snapshots_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_order_book_snapshots")),
        sa.UniqueConstraint("instrument_id", "final_update_id", name="uq_order_book_snapshots_instrument_id_final_update_id"),
    )
    op.create_index(
        "ix_order_book_snapshots_instrument_id_event_time",
        "order_book_snapshots",
        ["instrument_id", "event_time"],
        unique=False,
    )

    op.create_table(
        "order_book_levels",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.BigInteger(), nullable=False),
        sa.Column("side", sa.String(length=4), nullable=False),
        sa.Column("level_index", sa.Integer(), nullable=False),
        sa.Column("price", PRICE_NUMERIC, nullable=False),
        sa.Column("quantity", PRICE_NUMERIC, nullable=False),
        sa.Column("notional", PRICE_NUMERIC, nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["order_book_snapshots.id"], name=op.f("fk_order_book_levels_snapshot_id_order_book_snapshots"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_order_book_levels")),
        sa.UniqueConstraint("snapshot_id", "side", "level_index", name="uq_order_book_levels_snapshot_id_side_level_index"),
    )
    op.create_index(
        "ix_order_book_levels_snapshot_id_side",
        "order_book_levels",
        ["snapshot_id", "side"],
        unique=False,
    )

    op.create_table(
        "funding_rate_snapshots",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("funding_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("funding_rate", PRICE_NUMERIC, nullable=False),
        sa.Column("mark_price", PRICE_NUMERIC, nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_funding_rate_snapshots_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_funding_rate_snapshots")),
        sa.UniqueConstraint("instrument_id", "funding_time", name="uq_funding_rate_snapshots_instrument_id_funding_time"),
    )
    op.create_index(
        "ix_funding_rate_snapshots_instrument_id_funding_time",
        "funding_rate_snapshots",
        ["instrument_id", "funding_time"],
        unique=False,
    )

    op.create_table(
        "open_interest_snapshots",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("period", sa.String(length=16), nullable=False),
        sa.Column("snapshot_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open_interest", PRICE_NUMERIC, nullable=False),
        sa.Column("open_interest_value", PRICE_NUMERIC, nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["instrument_id"], ["market_instruments.id"], name=op.f("fk_open_interest_snapshots_instrument_id_market_instruments"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_open_interest_snapshots")),
        sa.UniqueConstraint("instrument_id", "period", "snapshot_time", name="uq_open_interest_snapshots_instrument_id_period_snapshot_time"),
    )
    op.create_index(
        "ix_open_interest_snapshots_instrument_id_snapshot_time",
        "open_interest_snapshots",
        ["instrument_id", "snapshot_time"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_open_interest_snapshots_instrument_id_snapshot_time", table_name="open_interest_snapshots")
    op.drop_table("open_interest_snapshots")
    op.drop_index("ix_funding_rate_snapshots_instrument_id_funding_time", table_name="funding_rate_snapshots")
    op.drop_table("funding_rate_snapshots")
    op.drop_index("ix_order_book_levels_snapshot_id_side", table_name="order_book_levels")
    op.drop_table("order_book_levels")
    op.drop_index("ix_order_book_snapshots_instrument_id_event_time", table_name="order_book_snapshots")
    op.drop_table("order_book_snapshots")
    op.drop_index("ix_market_trades_instrument_id_trade_time", table_name="market_trades")
    op.drop_table("market_trades")
    op.drop_index("ix_ohlcv_bars_instrument_id_interval_open_time", table_name="ohlcv_bars")
    op.drop_table("ohlcv_bars")
    op.drop_index("ix_market_instruments_exchange_id_status", table_name="market_instruments")
    op.drop_table("market_instruments")
    op.drop_index(op.f("ix_exchanges_code"), table_name="exchanges")
    op.drop_table("exchanges")
