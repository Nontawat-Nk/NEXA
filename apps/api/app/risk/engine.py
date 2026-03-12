from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from app.core.config import Settings
from app.db.repositories.paper_trading import PaperTradingRepository
from app.risk.allocator import AllocationBound, apply_fraction_bounds
from app.risk.helpers import correlation_bucket_for_symbol, exposure_fraction, quantize_fraction, quantize_quantity, utc_now
from app.risk.types import RiskDecision, RiskDecisionStatus, RiskReason
from app.trading.paper_broker import PaperBroker
from app.trading.types import MarketType, PersistedStrategySignal, TradingFeatureSnapshot


ZERO = Decimal("0")


@dataclass(frozen=True)
class ExposureState:
    gross_fraction: Decimal
    symbol_fraction: Decimal
    strategy_fraction: Decimal
    bucket_fraction: Decimal
    current_position_fraction: Decimal


class RiskEngine:
    def __init__(self, repository: PaperTradingRepository, settings: Settings) -> None:
        self.repository = repository
        self.settings = settings

    def evaluate(
        self,
        signal: PersistedStrategySignal,
        *,
        snapshot: TradingFeatureSnapshot | None = None,
    ) -> RiskDecision:
        summary = PaperBroker(self.repository, self.settings).portfolio_summary()
        equity = summary.equity
        requested_fraction = quantize_fraction(max(signal.payload.sizing_hint.notional_fraction, ZERO))
        requested_quantity = self._quantity_for_fraction(requested_fraction, signal.payload.entry, equity)
        bucket = correlation_bucket_for_symbol(signal.payload.symbol)
        exposures = self._build_exposure_state(signal=signal, equity=equity, bucket=bucket)
        now = utc_now()
        metadata = self._base_metadata(
            signal=signal,
            snapshot=snapshot,
            equity=equity,
            bucket=bucket,
            exposures=exposures,
            now=now,
        )

        if requested_fraction == ZERO:
            return RiskDecision(
                status=RiskDecisionStatus.APPROVED,
                requested_notional_fraction=requested_fraction,
                approved_notional_fraction=ZERO,
                requested_quantity=requested_quantity,
                approved_quantity=ZERO,
                gross_exposure_after=self._floor_fraction(exposures.gross_fraction - exposures.current_position_fraction),
                symbol_exposure_after=self._floor_fraction(exposures.symbol_fraction - exposures.current_position_fraction),
                strategy_exposure_after=self._floor_fraction(exposures.strategy_fraction - exposures.current_position_fraction),
                correlation_bucket=bucket,
                correlation_exposure_after=self._floor_fraction(exposures.bucket_fraction - exposures.current_position_fraction),
                metadata={**metadata, "decision_mode": "flatten"},
            )

        if equity <= ZERO:
            return self._reject(
                signal=signal,
                requested_fraction=requested_fraction,
                requested_quantity=requested_quantity,
                bucket=bucket,
                exposures=exposures,
                metadata=metadata,
                reason=RiskReason(
                    code="non_positive_equity",
                    message="Portfolio equity is not positive.",
                    metric="equity",
                    value=float(equity),
                    threshold=0.0,
                    comparison=">",
                ),
            )

        hard_reasons = self._hard_rejection_reasons(
            signal=signal,
            snapshot=snapshot,
            now=now,
        )
        if hard_reasons:
            return self._reject(
                signal=signal,
                requested_fraction=requested_fraction,
                requested_quantity=requested_quantity,
                bucket=bucket,
                exposures=exposures,
                metadata=metadata,
                reasons=hard_reasons,
            )

        bounds = self._allocation_bounds(
            signal=signal,
            exposures=exposures,
        )
        approved_fraction, resize_reasons = apply_fraction_bounds(requested_fraction, bounds)
        approved_quantity = self._quantity_for_fraction(approved_fraction, signal.payload.entry, equity)

        status = RiskDecisionStatus.APPROVED
        if approved_fraction <= ZERO:
            status = RiskDecisionStatus.REJECTED
        elif approved_fraction < requested_fraction:
            status = RiskDecisionStatus.RESIZED

        return RiskDecision(
            status=status,
            requested_notional_fraction=requested_fraction,
            approved_notional_fraction=approved_fraction,
            requested_quantity=requested_quantity,
            approved_quantity=approved_quantity,
            gross_exposure_after=self._floor_fraction(exposures.gross_fraction - exposures.current_position_fraction + approved_fraction),
            symbol_exposure_after=self._floor_fraction(exposures.symbol_fraction - exposures.current_position_fraction + approved_fraction),
            strategy_exposure_after=self._floor_fraction(exposures.strategy_fraction - exposures.current_position_fraction + approved_fraction),
            correlation_bucket=bucket,
            correlation_exposure_after=self._floor_fraction(exposures.bucket_fraction - exposures.current_position_fraction + approved_fraction),
            reasons=resize_reasons,
            metadata=metadata,
        )

    def _hard_rejection_reasons(
        self,
        *,
        signal: PersistedStrategySignal,
        snapshot: TradingFeatureSnapshot | None,
        now: datetime,
    ) -> list[RiskReason]:
        reasons: list[RiskReason] = []

        if self.settings.risk_kill_switch_enabled:
            reasons.append(
                RiskReason(
                    code="kill_switch_active",
                    message="Kill switch is enabled.",
                    metric="risk_kill_switch_enabled",
                    value=1.0,
                    threshold=0.0,
                    comparison="==",
                )
            )

        age_seconds = max((now - signal.payload.as_of_time).total_seconds(), 0.0)
        if age_seconds > float(self.settings.risk_stale_data_seconds):
            reasons.append(
                RiskReason(
                    code="stale_market_data",
                    message="Signal market data is stale.",
                    metric="feature_age_seconds",
                    value=age_seconds,
                    threshold=float(self.settings.risk_stale_data_seconds),
                    comparison="<=",
                )
            )

        estimated_slippage = self._estimated_slippage_bps(signal, snapshot)
        if estimated_slippage > self.settings.risk_max_estimated_slippage_bps:
            reasons.append(
                RiskReason(
                    code="slippage_guard",
                    message="Estimated slippage exceeds the configured guard.",
                    metric="estimated_slippage_bps",
                    value=float(estimated_slippage),
                    threshold=float(self.settings.risk_max_estimated_slippage_bps),
                    comparison="<=",
                )
            )

        day_start = now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        daily_realized_pnl, daily_fees = self.repository.get_trade_journal_totals_since(day_start)
        daily_net = daily_realized_pnl - daily_fees
        daily_loss_limit = (self.settings.paper_initial_capital * self.settings.risk_daily_loss_limit_fraction).copy_abs()
        if daily_net <= -daily_loss_limit:
            reasons.append(
                RiskReason(
                    code="daily_loss_guard",
                    message="Daily realized loss limit has been breached.",
                    metric="daily_realized_net_pnl",
                    value=float(daily_net),
                    threshold=float(-daily_loss_limit),
                    comparison=">=",
                )
            )

        return reasons

    def _allocation_bounds(
        self,
        *,
        signal: PersistedStrategySignal,
        exposures: ExposureState,
    ) -> list[AllocationBound]:
        requested_fraction = quantize_fraction(max(signal.payload.sizing_hint.notional_fraction, ZERO))
        stop_distance_fraction = self._stop_distance_fraction(signal)
        other_gross_fraction = self._floor_fraction(exposures.gross_fraction - exposures.current_position_fraction)
        other_symbol_fraction = self._floor_fraction(exposures.symbol_fraction - exposures.current_position_fraction)
        other_strategy_fraction = self._floor_fraction(exposures.strategy_fraction - exposures.current_position_fraction)
        other_bucket_fraction = self._floor_fraction(exposures.bucket_fraction - exposures.current_position_fraction)
        strategy_budget = self._strategy_budget_fraction(signal.payload.strategy.value)
        trade_risk_cap = ZERO
        if stop_distance_fraction > ZERO:
            trade_risk_cap = quantize_fraction(self.settings.risk_max_trade_risk_fraction / stop_distance_fraction)

        bounds = [
            AllocationBound(
                code="signal_max_position_cap",
                message="Signal max position cap reduced the target size.",
                metric="approved_notional_fraction",
                value=requested_fraction,
                threshold=signal.payload.sizing_hint.max_position_fraction,
                comparison="<=",
                limit_fraction=signal.payload.sizing_hint.max_position_fraction,
            ),
            AllocationBound(
                code="strategy_capital_budget",
                message="Strategy capital budget reduced the target size.",
                metric="strategy_exposure_after",
                value=quantize_fraction(other_strategy_fraction + requested_fraction),
                threshold=strategy_budget,
                comparison="<=",
                limit_fraction=strategy_budget - other_strategy_fraction,
            ),
            AllocationBound(
                code="correlated_exposure_cap",
                message="Correlated exposure cap reduced the target size.",
                metric="correlation_exposure_after",
                value=quantize_fraction(other_bucket_fraction + requested_fraction),
                threshold=self.settings.risk_correlated_bucket_cap_fraction,
                comparison="<=",
                limit_fraction=self.settings.risk_correlated_bucket_cap_fraction - other_bucket_fraction,
            ),
            AllocationBound(
                code="max_gross_exposure_cap",
                message="Max gross exposure reduced the target size.",
                metric="gross_exposure_after",
                value=quantize_fraction(other_gross_fraction + requested_fraction),
                threshold=self.settings.risk_max_gross_exposure_fraction,
                comparison="<=",
                limit_fraction=self.settings.risk_max_gross_exposure_fraction - other_gross_fraction,
            ),
            AllocationBound(
                code="per_symbol_cap",
                message="Per-symbol exposure cap reduced the target size.",
                metric="symbol_exposure_after",
                value=quantize_fraction(other_symbol_fraction + requested_fraction),
                threshold=self.settings.risk_per_symbol_cap_fraction,
                comparison="<=",
                limit_fraction=self.settings.risk_per_symbol_cap_fraction - other_symbol_fraction,
            ),
            AllocationBound(
                code="per_trade_risk_limit",
                message="Per-trade risk cap reduced the target size.",
                metric="trade_risk_fraction",
                value=quantize_fraction(requested_fraction * stop_distance_fraction),
                threshold=self.settings.risk_max_trade_risk_fraction,
                comparison="<=",
                limit_fraction=trade_risk_cap,
            ),
        ]

        return bounds

    def _build_exposure_state(
        self,
        *,
        signal: PersistedStrategySignal,
        equity: Decimal,
        bucket: str,
    ) -> ExposureState:
        gross_notional = ZERO
        symbol_notional = ZERO
        strategy_notional = ZERO
        bucket_notional = ZERO
        current_position_notional = ZERO

        current_position = self.repository.get_position(
            strategy=signal.payload.strategy.value,
            instrument_id=signal.instrument_id,
            interval=signal.payload.interval,
        )

        for position, instrument in self.repository.list_positions():
            mark_price = self.repository.get_latest_mark_price(position.instrument_id, position.interval) or position.average_entry_price or ZERO
            position_notional = abs(position.quantity) * mark_price
            gross_notional += position_notional

            if instrument.symbol == signal.payload.symbol:
                symbol_notional += position_notional
            if position.strategy == signal.payload.strategy.value:
                strategy_notional += position_notional
            if correlation_bucket_for_symbol(instrument.symbol) == bucket:
                bucket_notional += position_notional

        if current_position is not None:
            current_mark_price = (
                self.repository.get_latest_mark_price(current_position.instrument_id, current_position.interval)
                or current_position.average_entry_price
                or signal.payload.entry
            )
            current_position_notional = abs(current_position.quantity) * current_mark_price

        return ExposureState(
            gross_fraction=exposure_fraction(gross_notional, equity),
            symbol_fraction=exposure_fraction(symbol_notional, equity),
            strategy_fraction=exposure_fraction(strategy_notional, equity),
            bucket_fraction=exposure_fraction(bucket_notional, equity),
            current_position_fraction=exposure_fraction(current_position_notional, equity),
        )

    def _strategy_budget_fraction(self, strategy: str) -> Decimal:
        budgets = {
            "spot_trend_rotation": self.settings.risk_budget_spot_trend_rotation_fraction,
            "futures_momentum_orderflow": self.settings.risk_budget_futures_momentum_orderflow_fraction,
        }
        return budgets.get(strategy, self.settings.risk_max_gross_exposure_fraction)

    def _estimated_slippage_bps(
        self,
        signal: PersistedStrategySignal,
        snapshot: TradingFeatureSnapshot | None,
    ) -> Decimal:
        configured_slippage = (
            self.settings.paper_spot_slippage_bps
            if signal.payload.market_type is MarketType.SPOT
            else self.settings.paper_futures_slippage_bps
        )
        spread_component = ZERO
        if snapshot is not None and snapshot.micro_spread_bps is not None:
            spread_component = Decimal(str(snapshot.micro_spread_bps)) / Decimal("2")
        return quantize_fraction(configured_slippage + spread_component)

    def _stop_distance_fraction(self, signal: PersistedStrategySignal) -> Decimal:
        entry = abs(signal.payload.entry)
        if entry <= ZERO:
            return ZERO
        return quantize_fraction(abs(signal.payload.entry - signal.payload.stop) / entry)

    def _quantity_for_fraction(self, fraction: Decimal, entry: Decimal, equity: Decimal) -> Decimal:
        if fraction <= ZERO or entry <= ZERO or equity <= ZERO:
            return ZERO
        return quantize_quantity((equity * fraction) / entry)

    def _base_metadata(
        self,
        *,
        signal: PersistedStrategySignal,
        snapshot: TradingFeatureSnapshot | None,
        equity: Decimal,
        bucket: str,
        exposures: ExposureState,
        now: datetime,
    ) -> dict[str, str]:
        estimated_slippage = self._estimated_slippage_bps(signal, snapshot)
        return {
            "equity": str(equity),
            "evaluation_time": now.isoformat(),
            "feature_time": signal.payload.as_of_time.isoformat(),
            "feature_age_seconds": str(max(int((now - signal.payload.as_of_time).total_seconds()), 0)),
            "estimated_slippage_bps": str(estimated_slippage),
            "correlation_bucket": bucket,
            "current_gross_exposure_fraction": str(exposures.gross_fraction),
            "current_symbol_exposure_fraction": str(exposures.symbol_fraction),
            "current_strategy_exposure_fraction": str(exposures.strategy_fraction),
            "current_bucket_exposure_fraction": str(exposures.bucket_fraction),
        }

    def _floor_fraction(self, value: Decimal) -> Decimal:
        return quantize_fraction(max(value, ZERO))

    def _reject(
        self,
        *,
        signal: PersistedStrategySignal,
        requested_fraction: Decimal,
        requested_quantity: Decimal,
        bucket: str,
        exposures: ExposureState,
        metadata: dict[str, str],
        reason: RiskReason | None = None,
        reasons: list[RiskReason] | None = None,
    ) -> RiskDecision:
        rejection_reasons = reasons or ([reason] if reason is not None else [])
        return RiskDecision(
            status=RiskDecisionStatus.REJECTED,
            requested_notional_fraction=requested_fraction,
            approved_notional_fraction=ZERO,
            requested_quantity=requested_quantity,
            approved_quantity=ZERO,
            gross_exposure_after=self._floor_fraction(exposures.gross_fraction - exposures.current_position_fraction),
            symbol_exposure_after=self._floor_fraction(exposures.symbol_fraction - exposures.current_position_fraction),
            strategy_exposure_after=self._floor_fraction(exposures.strategy_fraction - exposures.current_position_fraction),
            correlation_bucket=bucket,
            correlation_exposure_after=self._floor_fraction(exposures.bucket_fraction - exposures.current_position_fraction),
            reasons=rejection_reasons,
            metadata=metadata,
        )
