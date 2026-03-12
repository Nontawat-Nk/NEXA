from __future__ import annotations

from datetime import datetime
from typing import Sequence, TypeVar

from app.features.types import CandleInput, FundingRateInput, OpenInterestInput, OrderBookSnapshotInput, TradeInput


T = TypeVar("T")


def select_closed_candles_as_of(candles: Sequence[CandleInput], as_of_time: datetime | None = None) -> list[CandleInput]:
    filtered = [candle for candle in candles if candle.is_closed and (as_of_time is None or candle.close_time <= as_of_time)]
    filtered.sort(key=lambda candle: candle.close_time)
    return filtered


def select_trades_as_of(trades: Sequence[TradeInput], as_of_time: datetime) -> list[TradeInput]:
    filtered = [trade for trade in trades if trade.trade_time <= as_of_time]
    filtered.sort(key=lambda trade: trade.trade_time)
    return filtered


def select_latest_snapshot_as_of(snapshot: OrderBookSnapshotInput | None, as_of_time: datetime) -> OrderBookSnapshotInput | None:
    if snapshot is None or snapshot.event_time > as_of_time:
        return None
    return snapshot


def select_latest_value_as_of(values: Sequence[T], as_of_time: datetime, timestamp_attr: str) -> T | None:
    eligible = [value for value in values if getattr(value, timestamp_attr) <= as_of_time]
    if not eligible:
        return None
    eligible.sort(key=lambda value: getattr(value, timestamp_attr))
    return eligible[-1]


def select_open_interest_window(values: Sequence[OpenInterestInput], as_of_time: datetime) -> list[OpenInterestInput]:
    filtered = [value for value in values if value.snapshot_time <= as_of_time]
    filtered.sort(key=lambda value: value.snapshot_time)
    return filtered


def select_latest_funding_as_of(values: Sequence[FundingRateInput], as_of_time: datetime) -> FundingRateInput | None:
    return select_latest_value_as_of(values, as_of_time, "funding_time")
