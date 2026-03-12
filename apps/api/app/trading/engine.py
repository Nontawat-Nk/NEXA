from __future__ import annotations

from collections.abc import Sequence

from app.core.config import Settings
from app.db.repositories.paper_trading import PaperTradingRepository
from app.db.repositories.risk import RiskRepository
from app.db.repositories.strategy_signals import StrategySignalRepository
from app.risk.engine import RiskEngine
from app.risk.types import RiskDecisionStatus
from app.trading.paper_broker import PaperBroker
from app.trading.strategies import (
    generate_futures_momentum_orderflow_signal,
    generate_spot_trend_rotation_signal,
)
from app.trading.types import PersistedStrategySignal, StrategyBatchResult, TradingFeatureSnapshot


def _rank_snapshots(snapshots: Sequence[TradingFeatureSnapshot]) -> dict[str, float]:
    scored = sorted(
        snapshots,
        key=lambda snapshot: (
            snapshot.trend_sma_20_gap_bps or 0.0,
            snapshot.momentum_return_20_bps or 0.0,
            snapshot.momentum_return_5_bps or 0.0,
        ),
        reverse=True,
    )
    if not scored:
        return {}
    denominator = max(len(scored) - 1, 1)
    return {snapshot.symbol: 1.0 - (index / denominator) for index, snapshot in enumerate(scored)}


class StrategyEngine:
    def __init__(self, signal_repository: StrategySignalRepository, paper_repository: PaperTradingRepository, settings: Settings) -> None:
        self.signal_repository = signal_repository
        self.paper_repository = paper_repository
        self.risk_repository = RiskRepository(signal_repository.session)
        self.settings = settings

    def run(self, *, interval: str, symbols: list[str] | None = None, execute_paper: bool = True) -> StrategyBatchResult:
        snapshots = self.signal_repository.list_latest_feature_snapshots(interval, symbols)
        regime = self.signal_repository.get_latest_regime_context(interval)
        if regime is None or not snapshots:
            return StrategyBatchResult()

        ranks = _rank_snapshots(snapshots)
        persisted_signals: list[PersistedStrategySignal] = []
        executed: list[int] = []
        broker = PaperBroker(self.paper_repository, self.settings)
        risk_engine = RiskEngine(self.paper_repository, self.settings)

        for snapshot in snapshots:
            spot_signal = generate_spot_trend_rotation_signal(
                snapshot,
                regime,
                cross_section_rank=ranks.get(snapshot.symbol, 0.0),
            )
            futures_signal = generate_futures_momentum_orderflow_signal(snapshot, regime)

            for payload in [spot_signal, futures_signal]:
                if payload is None:
                    continue
                persisted = self.signal_repository.upsert_signal(payload)
                persisted_signals.append(persisted)
                decision = risk_engine.evaluate(persisted, snapshot=snapshot)
                self.risk_repository.save_event(persisted, decision)

                if (
                    execute_paper
                    and self.settings.trading_mode.value == "paper"
                    and decision.status is not RiskDecisionStatus.REJECTED
                ):
                    execution = broker.execute_signal(
                        persisted,
                        approved_notional_fraction=decision.approved_notional_fraction,
                    )
                    if execution is not None and execution.executed:
                        executed.append(persisted.id)

        if persisted_signals or executed:
            self.signal_repository.session.commit()

        return StrategyBatchResult(signals=persisted_signals, executed_signals=executed)
