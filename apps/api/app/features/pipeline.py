from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from app.features.constants import FEATURE_VERSION
from app.features.definitions import FEATURE_NAME_SET
from app.features.derivatives import compute_derivatives_flow_features
from app.features.microstructure import compute_microstructure_features
from app.features.momentum import compute_momentum_features
from app.features.regime import RegimeClassifier
from app.features.trend import compute_trend_features
from app.features.types import ComputedFeatureSnapshot, FeatureInputBundle
from app.features.volatility import compute_volatility_features
from app.features.windowing import (
    select_closed_candles_as_of,
    select_latest_funding_as_of,
    select_latest_snapshot_as_of,
    select_open_interest_window,
    select_trades_as_of,
)


@dataclass(frozen=True)
class BatchPipelineResult:
    interval: str
    feature_snapshots: list[ComputedFeatureSnapshot]
    regime_state: object | None


def compute_feature_snapshot(bundle: FeatureInputBundle, *, feature_version: str = FEATURE_VERSION) -> ComputedFeatureSnapshot | None:
    candles = select_closed_candles_as_of(bundle.candles)
    if len(candles) < 2:
        return None

    as_of_time = candles[-1].close_time
    trades = select_trades_as_of(bundle.trades, as_of_time)
    order_book = select_latest_snapshot_as_of(bundle.order_book, as_of_time)
    funding_rate = select_latest_funding_as_of([bundle.funding_rate] if bundle.funding_rate else [], as_of_time)
    open_interest_window = select_open_interest_window(bundle.open_interest, as_of_time)

    features: dict[str, float | None] = {}
    features.update(compute_trend_features(candles))
    features.update(compute_momentum_features(candles))
    features.update(compute_volatility_features(candles))
    features.update(compute_microstructure_features(order_book, trades))
    features.update(compute_derivatives_flow_features(candles, funding_rate, open_interest_window))

    if set(features) != FEATURE_NAME_SET:
        missing = FEATURE_NAME_SET.difference(features)
        extra = set(features).difference(FEATURE_NAME_SET)
        raise ValueError(f"feature registry mismatch: missing={sorted(missing)}, extra={sorted(extra)}")

    return ComputedFeatureSnapshot(
        instrument_id=bundle.instrument_id,
        symbol=bundle.symbol,
        interval=bundle.interval,
        feature_version=feature_version,
        as_of_time=as_of_time,
        source_bar_open_time=candles[-1].open_time,
        source_bar_close_time=candles[-1].close_time,
        close_price=candles[-1].close_price,
        features=features,
        input_bar_count=len(candles),
        input_trade_count=len(trades),
        input_orderbook_levels=len(order_book.levels) if order_book else 0,
    )


class BatchFeaturePipeline:
    def __init__(self, repository, regime_classifier: RegimeClassifier | None = None) -> None:
        self.repository = repository
        self.regime_classifier = regime_classifier or RegimeClassifier()

    def run(self, *, interval: str, symbols: Sequence[str] | None = None, feature_version: str = FEATURE_VERSION) -> BatchPipelineResult:
        snapshots: list[ComputedFeatureSnapshot] = []

        for instrument_id, symbol in self.repository.list_instruments(symbols):
            bundle = self.repository.load_feature_input_bundle(instrument_id, symbol, interval)
            if bundle is None:
                continue
            snapshot = compute_feature_snapshot(bundle, feature_version=feature_version)
            if snapshot is None:
                continue
            self.repository.upsert_feature_snapshot(snapshot)
            snapshots.append(snapshot)

        regime_state = self.regime_classifier.classify(interval, snapshots, feature_version=feature_version)
        if regime_state is not None:
            self.repository.upsert_regime_state(regime_state)

        session = getattr(self.repository, "session", None)
        if session is not None and (snapshots or regime_state is not None):
            session.commit()

        return BatchPipelineResult(interval=interval, feature_snapshots=snapshots, regime_state=regime_state)
