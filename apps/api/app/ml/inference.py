from __future__ import annotations

from decimal import Decimal

from app.backtesting.strategies import rank_snapshots
from app.db.models import FeatureSnapshot, MarketInstrument, RegimeState, StrategySignal
from app.db.repositories.features import FeatureStoreRepository
from app.db.repositories.strategy_signals import StrategySignalRepository
from app.ml.artifacts import ArtifactStore
from app.ml.feature_schema import build_ml_feature_map
from app.ml.types import PredictionResult
from app.trading.types import (
    MarketType,
    SignalDirection,
    SignalReason,
    SignalTarget,
    SizingHint,
    StrategyName,
    StrategySignalPayload,
    TradingFeatureSnapshot,
    TradingRegimeState,
)


class MlInferenceService:
    def __init__(self, session, settings) -> None:
        self.session = session
        self.settings = settings
        self.signal_repository = StrategySignalRepository(session)
        self.feature_repository = FeatureStoreRepository(session)
        self.artifact_store = ArtifactStore(artifact_root=settings.ml_artifact_root)

    def score_latest_signals(
        self,
        *,
        artifact_name: str,
        model_name: str | None,
        limit: int,
        strategy: StrategyName | None,
        symbol: str | None,
    ) -> list[PredictionResult]:
        manifest = self.artifact_store.load_manifest(artifact_name)
        resolved_model_name = model_name or manifest.default_model_name
        artifact = self.artifact_store.load_model_artifact(artifact_name, resolved_model_name)
        model = self.artifact_store.load_model(artifact_name, resolved_model_name)

        rows = self.signal_repository.list_latest_signals(limit=limit, strategy=strategy, symbol=symbol)
        predictions: list[PredictionResult] = []
        cross_section_cache: dict[tuple[str, object], dict[str, float]] = {}

        for signal_row, instrument in rows:
            feature_row = self.feature_repository.get_feature_snapshot_at_or_before(
                symbol=instrument.symbol,
                interval=signal_row.interval,
                as_of_time=signal_row.as_of_time,
            )
            regime_row = self.feature_repository.get_regime_state_at_or_before(signal_row.interval, signal_row.as_of_time)
            if feature_row is None or regime_row is None:
                continue

            feature_snapshot, _ = feature_row
            trading_snapshot = to_trading_feature_snapshot(feature_snapshot, instrument)
            trading_regime = to_trading_regime_state(regime_row)
            payload = deserialize_signal(signal_row, instrument.symbol)
            cache_key = (signal_row.interval, signal_row.as_of_time)
            if cache_key not in cross_section_cache:
                cross_section_cache[cache_key] = self._cross_section_ranks(signal_row.interval, signal_row.as_of_time)
            feature_map = build_ml_feature_map(
                signal=payload,
                snapshot=trading_snapshot,
                regime=trading_regime,
                cross_section_rank=cross_section_cache[cache_key].get(instrument.symbol, 0.0),
            )
            vector = [[feature_map.get(name, 0.0) for name in artifact.feature_names]]
            probability = model.predict_probabilities(vector)[0]
            predictions.append(
                PredictionResult(
                    artifact_name=artifact_name,
                    model_name=resolved_model_name,
                    signal_id=signal_row.id,
                    strategy=signal_row.strategy,
                    symbol=instrument.symbol,
                    market_type=signal_row.market_type,
                    interval=signal_row.interval,
                    direction=signal_row.direction,
                    regime=signal_row.regime,
                    as_of_time=signal_row.as_of_time,
                    probability=probability,
                    threshold=artifact.threshold,
                    filter_passed=probability >= artifact.threshold,
                )
            )
        return predictions

    def load_model_summary(self, *, artifact_name: str, model_name: str | None):
        manifest = self.artifact_store.load_manifest(artifact_name)
        resolved_model_name = model_name or manifest.default_model_name
        artifact = self.artifact_store.load_model_artifact(artifact_name, resolved_model_name)
        return manifest, artifact

    def _cross_section_ranks(self, interval: str, as_of_time) -> dict[str, float]:
        snapshots: list[TradingFeatureSnapshot] = []
        for _instrument_id, symbol in self.feature_repository.list_instruments():
            row = self.feature_repository.get_feature_snapshot_at_or_before(
                symbol=symbol,
                interval=interval,
                as_of_time=as_of_time,
            )
            if row is None:
                continue
            feature_snapshot, instrument = row
            snapshots.append(to_trading_feature_snapshot(feature_snapshot, instrument))
        return rank_snapshots(snapshots)


def deserialize_signal(signal_row: StrategySignal, symbol: str) -> StrategySignalPayload:
    return StrategySignalPayload(
        strategy=StrategyName(signal_row.strategy),
        market_type=MarketType(signal_row.market_type),
        symbol=symbol,
        interval=signal_row.interval,
        as_of_time=signal_row.as_of_time,
        direction=SignalDirection(signal_row.direction),
        confidence=signal_row.confidence,
        regime=signal_row.regime,
        reasons=[
            SignalReason(
                code=item["code"],
                message=item["message"],
                metric=item["metric"],
                value=float(item["value"]),
                threshold=float(item["threshold"]),
                comparison=item["comparison"],
            )
            for item in signal_row.reasons
        ],
        entry=signal_row.entry_price,
        stop=signal_row.stop_price,
        targets=[SignalTarget(label=item["label"], price=Decimal(item["price"])) for item in signal_row.targets],
        rr=signal_row.risk_reward_ratio,
        sizing_hint=SizingHint(
            notional_fraction=Decimal(signal_row.sizing_hint["notional_fraction"]),
            max_position_fraction=Decimal(signal_row.sizing_hint["max_position_fraction"]),
            risk_fraction=Decimal(signal_row.sizing_hint["risk_fraction"]),
        ),
        signal_version=signal_row.signal_version,
    )


def to_trading_feature_snapshot(row: FeatureSnapshot, instrument: MarketInstrument) -> TradingFeatureSnapshot:
    return TradingFeatureSnapshot(
        instrument_id=instrument.id,
        symbol=instrument.symbol,
        interval=row.interval,
        as_of_time=row.as_of_time,
        feature_version=row.feature_version,
        close_price=row.close_price,
        trend_sma_20_gap_bps=_decimal_to_float(row.trend_sma_20_gap_bps),
        trend_sma_50_gap_bps=_decimal_to_float(row.trend_sma_50_gap_bps),
        trend_ema_21_slope_bps=_decimal_to_float(row.trend_ema_21_slope_bps),
        momentum_return_1_bps=_decimal_to_float(row.momentum_return_1_bps),
        momentum_return_5_bps=_decimal_to_float(row.momentum_return_5_bps),
        momentum_return_20_bps=_decimal_to_float(row.momentum_return_20_bps),
        momentum_rsi_14=_decimal_to_float(row.momentum_rsi_14),
        volatility_realized_20=_decimal_to_float(row.volatility_realized_20),
        volatility_atr_14_bps=_decimal_to_float(row.volatility_atr_14_bps),
        volatility_range_20_bps=_decimal_to_float(row.volatility_range_20_bps),
        micro_spread_bps=_decimal_to_float(row.micro_spread_bps),
        micro_orderbook_imbalance_top5=_decimal_to_float(row.micro_orderbook_imbalance_top5),
        micro_trade_imbalance_50=_decimal_to_float(row.micro_trade_imbalance_50),
        derivatives_funding_rate=_decimal_to_float(row.derivatives_funding_rate),
        derivatives_open_interest_change_1_pct=_decimal_to_float(row.derivatives_open_interest_change_1_pct),
        derivatives_open_interest_value=_decimal_to_float(row.derivatives_open_interest_value),
        flow_taker_buy_ratio_20=_decimal_to_float(row.flow_taker_buy_ratio_20),
    )


def to_trading_regime_state(row: RegimeState) -> TradingRegimeState:
    return TradingRegimeState(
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
    )


def _decimal_to_float(value) -> float | None:
    return float(value) if value is not None else None
