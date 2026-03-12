from __future__ import annotations

from datetime import datetime, timezone

from app.arbitrage.monitors import (
    ArbitrageMonitorSettings,
    find_cross_exchange_spread_arbitrage,
    find_perp_spot_funding_arbitrage,
    find_triangular_arbitrage,
)
from app.arbitrage.ranking import rank_opportunities
from app.arbitrage.types import FundingSnapshot, QuoteSnapshot
from app.core.config import Settings
from app.db.repositories.arbitrage import ArbitrageOpportunityRepository, FundingView, QuoteView


def refresh_ranked_opportunities(session, settings: Settings):
    repository = ArbitrageOpportunityRepository(session)
    quotes = [_to_quote_snapshot(view) for view in repository.list_latest_quotes(max_age_seconds=settings.arbitrage_max_quote_age_seconds)]
    funding = {
        instrument_id: _to_funding_snapshot(view)
        for instrument_id, view in repository.list_latest_funding_rates(
            max_age_seconds=settings.arbitrage_max_funding_age_seconds
        ).items()
    }
    monitor_settings = ArbitrageMonitorSettings(
        reference_notional=settings.arbitrage_reference_notional,
        min_net_edge_bps=settings.arbitrage_min_net_edge_bps,
        max_funding_age_seconds=settings.arbitrage_max_funding_age_seconds,
        funding_horizon_hours=settings.arbitrage_funding_horizon_hours,
        spot_fee_bps=settings.paper_spot_fee_bps,
        spot_slippage_bps=settings.paper_spot_slippage_bps,
        futures_fee_bps=settings.paper_futures_fee_bps,
        futures_slippage_bps=settings.paper_futures_slippage_bps,
    )

    opportunities = [
        *find_perp_spot_funding_arbitrage(quotes=quotes, funding_by_instrument=funding, settings=monitor_settings),
        *find_cross_exchange_spread_arbitrage(quotes=quotes, settings=monitor_settings),
        *find_triangular_arbitrage(quotes=quotes, settings=monitor_settings),
    ]
    ranked = rank_opportunities([item for item in opportunities if item.gross_edge_bps > 0])
    evaluated_at = datetime.now(timezone.utc)
    repository.replace_opportunities(
        [
            {
                "opportunity_key": opportunity.opportunity_key,
                "opportunity_type": opportunity.opportunity_type,
                "symbol": opportunity.symbol,
                "path": opportunity.path,
                "direction": opportunity.direction,
                "primary_exchange": opportunity.primary_exchange,
                "secondary_exchange": opportunity.secondary_exchange,
                "execution_mode": opportunity.execution_mode,
                "feasible": opportunity.feasible,
                "rank": opportunity.rank,
                "as_of_time": opportunity.as_of_time,
                "evaluated_at": evaluated_at,
                "gross_edge_bps": opportunity.gross_edge_bps,
                "net_edge_bps": opportunity.net_edge_bps,
                "fee_bps": opportunity.fee_bps,
                "slippage_bps": opportunity.slippage_bps,
                "funding_edge_bps": opportunity.funding_edge_bps,
                "estimated_profit_quote": opportunity.estimated_profit_quote,
                "reference_notional": opportunity.reference_notional,
                "reasons": [
                    {
                        "code": reason.code,
                        "message": reason.message,
                        "metric": reason.metric,
                        "value": reason.value,
                        "threshold": reason.threshold,
                        "comparison": reason.comparison,
                    }
                    for reason in opportunity.reasons
                ],
                "legs": [
                    {
                        "exchange": leg.exchange,
                        "symbol": leg.symbol,
                        "market_type": leg.market_type,
                        "side": leg.side,
                        "reference_price": str(leg.reference_price),
                        "fee_bps": str(leg.fee_bps),
                        "slippage_bps": str(leg.slippage_bps),
                        "role": leg.role,
                    }
                    for leg in opportunity.legs
                ],
                "metadata_json": opportunity.metadata,
            }
            for opportunity in ranked
        ]
    )
    session.commit()
    return repository.list_ranked_opportunities(limit=200, feasible_only=False)


def list_ranked_opportunities(session, *, limit: int, feasible_only: bool, refresh: bool, settings: Settings):
    repository = ArbitrageOpportunityRepository(session)
    rows = refresh_ranked_opportunities(session, settings) if refresh else repository.list_ranked_opportunities(limit=limit, feasible_only=feasible_only)
    if feasible_only:
        rows = [row for row in rows if row.feasible]
    return rows[:limit]


def _to_quote_snapshot(view: QuoteView) -> QuoteSnapshot:
    market_type = "spot" if not view.contract_type or view.contract_type.upper() == "SPOT" else "futures"
    return QuoteSnapshot(
        instrument_id=view.instrument_id,
        exchange_code=view.exchange_code,
        exchange_name=view.exchange_name,
        symbol=view.symbol,
        base_asset=view.base_asset,
        quote_asset=view.quote_asset,
        market_type=market_type,
        contract_type=view.contract_type,
        event_time=view.event_time,
        best_bid_price=view.best_bid_price,
        best_bid_quantity=view.best_bid_quantity,
        best_ask_price=view.best_ask_price,
        best_ask_quantity=view.best_ask_quantity,
        spread=view.spread,
        depth_levels=view.depth_levels,
    )


def _to_funding_snapshot(view: FundingView) -> FundingSnapshot:
    return FundingSnapshot(
        instrument_id=view.instrument_id,
        funding_time=view.funding_time,
        funding_rate=view.funding_rate,
        mark_price=view.mark_price,
    )
