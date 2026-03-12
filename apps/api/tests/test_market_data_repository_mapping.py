from decimal import Decimal

from app.db.models import FundingRateSnapshot, MarketInstrument, MarketTrade, OhlcvBar, OpenInterestSnapshot, OrderBookLevel, OrderBookSnapshot
from app.db.repositories.market_data import (
    map_funding_rate_to_row,
    map_ohlcv_bar_to_row,
    map_open_interest_to_row,
    map_orderbook_snapshot_to_rows,
    map_symbol_metadata_to_row,
    map_trade_to_row,
)
from app.market_data.types import (
    NormalizedFundingRate,
    NormalizedOhlcvBar,
    NormalizedOpenInterest,
    NormalizedOrderBookLevel,
    NormalizedOrderBookSnapshot,
    NormalizedSymbolMetadata,
    NormalizedTrade,
)


def test_repository_mappers_match_orm_models():
    metadata = NormalizedSymbolMetadata(
        exchange_code="BINANCE_FUTURES",
        symbol="BTCUSDT",
        base_asset="BTC",
        quote_asset="USDT",
        status="TRADING",
        contract_type="PERPETUAL",
        price_precision=2,
        quantity_precision=3,
        tick_size=Decimal("0.10"),
        step_size=Decimal("0.001"),
    )
    bar = NormalizedOhlcvBar(
        symbol="BTCUSDT",
        interval="1m",
        open_time="2026-03-12T00:00:00Z",
        close_time="2026-03-12T00:00:59.999000Z",
        open_price=Decimal("62000.1"),
        high_price=Decimal("62100.0"),
        low_price=Decimal("61950.0"),
        close_price=Decimal("62050.5"),
        volume=Decimal("123.45"),
        quote_volume=Decimal("7654321.12"),
        trade_count=42,
        taker_buy_base_volume=Decimal("55.5"),
        taker_buy_quote_volume=Decimal("3445678.90"),
    )
    trade = NormalizedTrade(
        symbol="BTCUSDT",
        trade_id=1001,
        event_time="2026-03-12T00:00:01Z",
        trade_time="2026-03-12T00:00:00.999000Z",
        price=Decimal("62000.5"),
        quantity=Decimal("0.01"),
        quote_quantity=Decimal("620.005"),
        is_buyer_maker=True,
    )
    order_book = NormalizedOrderBookSnapshot(
        symbol="BTCUSDT",
        event_time="2026-03-12T00:00:02Z",
        transaction_time="2026-03-12T00:00:01.999000Z",
        first_update_id=10,
        final_update_id=12,
        previous_final_update_id=9,
        depth_levels=2,
        bids=[
            NormalizedOrderBookLevel(side="bid", level_index=0, price=Decimal("62000.0"), quantity=Decimal("1.2"), notional=Decimal("74400.0"))
        ],
        asks=[
            NormalizedOrderBookLevel(side="ask", level_index=0, price=Decimal("62000.5"), quantity=Decimal("1.0"), notional=Decimal("62000.5"))
        ],
    )
    funding = NormalizedFundingRate(
        symbol="BTCUSDT",
        funding_time="2026-03-12T08:00:00Z",
        funding_rate=Decimal("0.0001"),
        mark_price=Decimal("62010.0"),
    )
    open_interest = NormalizedOpenInterest(
        symbol="BTCUSDT",
        period="5m",
        snapshot_time="2026-03-12T00:05:00Z",
        open_interest=Decimal("12345.678"),
        open_interest_value=Decimal("765432100.0"),
    )

    instrument_row = map_symbol_metadata_to_row(1, metadata)
    ohlcv_row = map_ohlcv_bar_to_row(1, bar)
    trade_row = map_trade_to_row(1, trade)
    snapshot_row, level_rows = map_orderbook_snapshot_to_rows(1, order_book)
    funding_row = map_funding_rate_to_row(1, funding)
    open_interest_row = map_open_interest_to_row(1, open_interest)

    instrument = MarketInstrument(**instrument_row)
    ohlcv = OhlcvBar(**ohlcv_row)
    trade_model = MarketTrade(**trade_row)
    snapshot = OrderBookSnapshot(**snapshot_row)
    level = OrderBookLevel(snapshot_id=1, **level_rows[0])
    funding_model = FundingRateSnapshot(**funding_row)
    open_interest_model = OpenInterestSnapshot(**open_interest_row)

    assert instrument.symbol == "BTCUSDT"
    assert ohlcv.interval == "1m"
    assert trade_model.trade_id == 1001
    assert snapshot.final_update_id == 12
    assert level.side == "bid"
    assert funding_model.funding_rate == Decimal("0.0001")
    assert open_interest_model.period == "5m"
