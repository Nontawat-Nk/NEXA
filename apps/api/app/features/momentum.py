from __future__ import annotations

from app.features.helpers import bps_change
from app.features.types import CandleInput


def compute_rsi(closes: list[float], window: int = 14) -> float | None:
    if len(closes) < window + 1:
        return None

    deltas = [closes[index] - closes[index - 1] for index in range(1, len(closes))]
    gains = [max(delta, 0.0) for delta in deltas]
    losses = [abs(min(delta, 0.0)) for delta in deltas]

    average_gain = sum(gains[:window]) / window
    average_loss = sum(losses[:window]) / window

    for gain, loss in zip(gains[window:], losses[window:]):
        average_gain = ((average_gain * (window - 1)) + gain) / window
        average_loss = ((average_loss * (window - 1)) + loss) / window

    if average_loss == 0:
        return 100.0
    relative_strength = average_gain / average_loss
    return 100.0 - (100.0 / (1.0 + relative_strength))


def compute_momentum_features(candles: list[CandleInput]) -> dict[str, float | None]:
    closes = [candle.close_price for candle in candles]
    latest_close = closes[-1]

    def return_over(lookback: int) -> float | None:
        if len(closes) < lookback + 1:
            return None
        return bps_change(latest_close, closes[-lookback - 1])

    return {
        "momentum_return_1_bps": return_over(1),
        "momentum_return_5_bps": return_over(5),
        "momentum_return_20_bps": return_over(20),
        "momentum_rsi_14": compute_rsi(closes, 14),
    }
