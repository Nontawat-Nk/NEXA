from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.db.repositories.features import FeatureStoreRepository
from app.schemas.features import FeatureSnapshotResponse, RegimeReasonResponse, RegimeStateResponse


def _maybe_float(value) -> float | None:
    return float(value) if value is not None else None


def build_latest_feature_response(session: Session, symbol: str, interval: str) -> FeatureSnapshotResponse:
    repository = FeatureStoreRepository(session)
    row = repository.get_latest_feature_snapshot(symbol, interval)
    if row is None:
        raise HTTPException(status_code=404, detail=f"No feature snapshot found for {symbol.upper()} {interval}")

    snapshot, instrument = row
    return FeatureSnapshotResponse(
        symbol=instrument.symbol,
        interval=snapshot.interval,
        feature_version=snapshot.feature_version,
        as_of_time=snapshot.as_of_time,
        source_bar_open_time=snapshot.source_bar_open_time,
        source_bar_close_time=snapshot.source_bar_close_time,
        close_price=float(snapshot.close_price),
        trend_sma_20_gap_bps=_maybe_float(snapshot.trend_sma_20_gap_bps),
        trend_sma_50_gap_bps=_maybe_float(snapshot.trend_sma_50_gap_bps),
        trend_ema_21_slope_bps=_maybe_float(snapshot.trend_ema_21_slope_bps),
        momentum_return_1_bps=_maybe_float(snapshot.momentum_return_1_bps),
        momentum_return_5_bps=_maybe_float(snapshot.momentum_return_5_bps),
        momentum_return_20_bps=_maybe_float(snapshot.momentum_return_20_bps),
        momentum_rsi_14=_maybe_float(snapshot.momentum_rsi_14),
        volatility_realized_20=_maybe_float(snapshot.volatility_realized_20),
        volatility_atr_14_bps=_maybe_float(snapshot.volatility_atr_14_bps),
        volatility_range_20_bps=_maybe_float(snapshot.volatility_range_20_bps),
        micro_spread_bps=_maybe_float(snapshot.micro_spread_bps),
        micro_orderbook_imbalance_top5=_maybe_float(snapshot.micro_orderbook_imbalance_top5),
        micro_trade_imbalance_50=_maybe_float(snapshot.micro_trade_imbalance_50),
        derivatives_funding_rate=_maybe_float(snapshot.derivatives_funding_rate),
        derivatives_open_interest_change_1_pct=_maybe_float(snapshot.derivatives_open_interest_change_1_pct),
        derivatives_open_interest_value=_maybe_float(snapshot.derivatives_open_interest_value),
        flow_taker_buy_ratio_20=_maybe_float(snapshot.flow_taker_buy_ratio_20),
        input_bar_count=snapshot.input_bar_count,
        input_trade_count=snapshot.input_trade_count,
        input_orderbook_levels=snapshot.input_orderbook_levels,
    )


def build_latest_regime_response(session: Session, interval: str) -> RegimeStateResponse:
    repository = FeatureStoreRepository(session)
    row = repository.get_latest_regime_state(interval)
    if row is None:
        raise HTTPException(status_code=404, detail=f"No regime state found for {interval}")

    return RegimeStateResponse(
        interval=row.interval,
        feature_version=row.feature_version,
        as_of_time=row.as_of_time,
        regime=row.regime,
        confidence=float(row.confidence),
        trend_score=float(row.trend_score),
        momentum_score=float(row.momentum_score),
        volatility_score=float(row.volatility_score),
        breadth_score=float(row.breadth_score),
        leverage_score=float(row.leverage_score),
        liquidity_score=float(row.liquidity_score),
        instrument_count=row.instrument_count,
        leader_symbol=row.leader_symbol,
        reason_bundle=[
            RegimeReasonResponse(
                key=item["key"],
                value=float(item["value"]),
                threshold=float(item["threshold"]),
                comparison=item["comparison"],
                message=item["message"],
            )
            for item in row.reason_bundle
        ],
    )
