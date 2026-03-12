from datetime import datetime, timedelta, timezone

import pytest

from app.features.derivatives import compute_derivatives_flow_features
from app.features.microstructure import compute_microstructure_features
from app.features.momentum import compute_momentum_features
from app.features.trend import compute_trend_features
from app.features.types import CandleInput, FundingRateInput, OpenInterestInput, OrderBookLevelInput, OrderBookSnapshotInput, TradeInput
from app.features.volatility import compute_volatility_features


def make_candles(count: int) -> list[CandleInput]:
    start = datetime(2026, 3, 12, 0, 0, tzinfo=timezone.utc)
    candles: list[CandleInput] = []
    for index in range(count):
        close_price = 100.0 + index
        candles.append(
            CandleInput(
                open_time=start + timedelta(minutes=index),
                close_time=start + timedelta(minutes=index, seconds=59),
                open_price=close_price - 0.5,
                high_price=close_price + 1.0,
                low_price=close_price - 1.0,
                close_price=close_price,
                volume=10.0 + index,
                quote_volume=(10.0 + index) * close_price,
                taker_buy_quote_volume=((10.0 + index) * close_price) * 0.55,
                is_closed=True,
            )
        )
    return candles


def test_feature_modules_compute_deterministic_outputs():
    candles = make_candles(60)
    trades = [
        TradeInput(
            trade_time=candles[-1].close_time - timedelta(seconds=1),
            price=159.0,
            quantity=0.5,
            quote_quantity=79.5,
            is_buyer_maker=False,
        ),
        TradeInput(
            trade_time=candles[-1].close_time - timedelta(milliseconds=500),
            price=159.1,
            quantity=0.4,
            quote_quantity=63.64,
            is_buyer_maker=True,
        ),
    ]
    order_book = OrderBookSnapshotInput(
        event_time=candles[-1].close_time,
        best_bid_price=159.9,
        best_bid_quantity=2.0,
        best_ask_price=160.1,
        best_ask_quantity=1.5,
        levels=[
            OrderBookLevelInput(side="bid", level_index=0, price=159.9, quantity=2.0),
            OrderBookLevelInput(side="bid", level_index=1, price=159.8, quantity=1.8),
            OrderBookLevelInput(side="ask", level_index=0, price=160.1, quantity=1.5),
            OrderBookLevelInput(side="ask", level_index=1, price=160.2, quantity=1.2),
        ],
    )
    funding = FundingRateInput(funding_time=candles[-1].close_time, funding_rate=0.0004, mark_price=160.0)
    open_interest = [
        OpenInterestInput(snapshot_time=candles[-2].close_time, open_interest=1_000.0, open_interest_value=160_000.0),
        OpenInterestInput(snapshot_time=candles[-1].close_time, open_interest=1_050.0, open_interest_value=168_000.0),
    ]

    trend = compute_trend_features(candles)
    momentum = compute_momentum_features(candles)
    volatility = compute_volatility_features(candles)
    micro = compute_microstructure_features(order_book, trades)
    derivatives = compute_derivatives_flow_features(candles, funding, open_interest)

    assert trend["trend_sma_20_gap_bps"] > 0
    assert momentum["momentum_return_5_bps"] > 0
    assert momentum["momentum_rsi_14"] == pytest.approx(100.0)
    assert volatility["volatility_realized_20"] is not None
    assert micro["micro_spread_bps"] == pytest.approx(12.5)
    assert micro["micro_trade_imbalance_50"] == pytest.approx(0.1108006148)
    assert derivatives["derivatives_funding_rate"] == pytest.approx(0.0004)
    assert derivatives["derivatives_open_interest_change_1_pct"] == pytest.approx(5.0)
    assert derivatives["flow_taker_buy_ratio_20"] == pytest.approx(0.55)
