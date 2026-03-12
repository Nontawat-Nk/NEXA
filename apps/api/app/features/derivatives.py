from __future__ import annotations

from app.features.helpers import pct_change, safe_ratio
from app.features.types import CandleInput, FundingRateInput, OpenInterestInput


def compute_taker_buy_ratio(candles: list[CandleInput], window: int = 20) -> float | None:
    if not candles:
        return None
    window_candles = candles[-window:]
    taker_buy = sum(candle.taker_buy_quote_volume for candle in window_candles)
    total_quote_volume = sum(candle.quote_volume for candle in window_candles)
    return safe_ratio(taker_buy, total_quote_volume)


def compute_open_interest_change(open_interest_window: list[OpenInterestInput]) -> float | None:
    if len(open_interest_window) < 2:
        return None
    latest = open_interest_window[-1]
    previous = open_interest_window[-2]
    return pct_change(latest.open_interest, previous.open_interest)


def compute_derivatives_flow_features(
    candles: list[CandleInput],
    funding_rate: FundingRateInput | None,
    open_interest_window: list[OpenInterestInput],
) -> dict[str, float | None]:
    latest_open_interest = open_interest_window[-1] if open_interest_window else None
    return {
        "derivatives_funding_rate": funding_rate.funding_rate if funding_rate else None,
        "derivatives_open_interest_change_1_pct": compute_open_interest_change(open_interest_window),
        "derivatives_open_interest_value": latest_open_interest.open_interest_value if latest_open_interest else None,
        "flow_taker_buy_ratio_20": compute_taker_buy_ratio(candles, 20),
    }
