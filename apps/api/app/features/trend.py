from __future__ import annotations

from app.features.helpers import bps_change, exponential_moving_average, simple_moving_average
from app.features.types import CandleInput


def compute_trend_features(candles: list[CandleInput]) -> dict[str, float | None]:
    closes = [candle.close_price for candle in candles]
    latest_close = closes[-1]
    sma_20 = simple_moving_average(closes, 20)
    sma_50 = simple_moving_average(closes, 50)
    ema_21_current = exponential_moving_average(closes, 21)
    ema_21_previous = exponential_moving_average(closes[:-1], 21) if len(closes) >= 22 else None

    return {
        "trend_sma_20_gap_bps": bps_change(latest_close, sma_20) if sma_20 is not None else None,
        "trend_sma_50_gap_bps": bps_change(latest_close, sma_50) if sma_50 is not None else None,
        "trend_ema_21_slope_bps": bps_change(ema_21_current, ema_21_previous) if ema_21_current is not None and ema_21_previous is not None else None,
    }
