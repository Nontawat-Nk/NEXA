from __future__ import annotations

from app.features.helpers import average, realized_volatility, safe_ratio, true_range
from app.features.types import CandleInput


def compute_volatility_features(candles: list[CandleInput]) -> dict[str, float | None]:
    closes = [candle.close_price for candle in candles]
    latest_close = closes[-1]

    atr_14 = None
    if len(candles) >= 15:
        ranges = [
            true_range(candles[index].high_price, candles[index].low_price, candles[index - 1].close_price)
            for index in range(len(candles) - 14, len(candles))
        ]
        atr_14 = average(ranges)

    range_20 = None
    if len(candles) >= 20:
        window = candles[-20:]
        range_20 = max(candle.high_price for candle in window) - min(candle.low_price for candle in window)

    atr_14_bps = None
    if atr_14 is not None:
        ratio = safe_ratio(atr_14, latest_close)
        atr_14_bps = None if ratio is None else ratio * 10_000.0

    range_20_bps = None
    if range_20 is not None:
        ratio = safe_ratio(range_20, latest_close)
        range_20_bps = None if ratio is None else ratio * 10_000.0

    return {
        "volatility_realized_20": realized_volatility(closes, 20),
        "volatility_atr_14_bps": atr_14_bps,
        "volatility_range_20_bps": range_20_bps,
    }
