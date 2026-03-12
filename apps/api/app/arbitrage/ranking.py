from __future__ import annotations

from app.arbitrage.types import ArbitrageOpportunityCandidate


def rank_opportunities(opportunities: list[ArbitrageOpportunityCandidate]) -> list[ArbitrageOpportunityCandidate]:
    ordered = sorted(
        opportunities,
        key=lambda item: (
            not item.feasible,
            -float(item.net_edge_bps),
            -float(item.gross_edge_bps),
            item.as_of_time,
            item.opportunity_key,
        ),
    )
    return [
        ArbitrageOpportunityCandidate(
            opportunity_key=item.opportunity_key,
            opportunity_type=item.opportunity_type,
            symbol=item.symbol,
            path=item.path,
            direction=item.direction,
            primary_exchange=item.primary_exchange,
            secondary_exchange=item.secondary_exchange,
            execution_mode=item.execution_mode,
            feasible=item.feasible,
            as_of_time=item.as_of_time,
            gross_edge_bps=item.gross_edge_bps,
            net_edge_bps=item.net_edge_bps,
            fee_bps=item.fee_bps,
            slippage_bps=item.slippage_bps,
            funding_edge_bps=item.funding_edge_bps,
            estimated_profit_quote=item.estimated_profit_quote,
            reference_notional=item.reference_notional,
            reasons=item.reasons,
            legs=item.legs,
            metadata=item.metadata,
            rank=index + 1,
        )
        for index, item in enumerate(ordered)
    ]
