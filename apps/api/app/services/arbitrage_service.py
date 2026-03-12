from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from app.arbitrage.service import list_ranked_opportunities
from app.core.config import Settings
from app.schemas.arbitrage import ArbitrageLegResponse, ArbitrageOpportunityResponse, ArbitrageReasonResponse


def build_ranked_arbitrage_response(
    session: Session,
    settings: Settings,
    *,
    limit: int,
    feasible_only: bool,
    refresh: bool,
) -> list[ArbitrageOpportunityResponse]:
    rows = list_ranked_opportunities(
        session,
        limit=limit,
        feasible_only=feasible_only,
        refresh=refresh,
        settings=settings,
    )
    return [
        ArbitrageOpportunityResponse(
            key=row.opportunity_key,
            opportunity_type=row.opportunity_type,
            symbol=row.symbol,
            path=row.path,
            direction=row.direction,
            primary_exchange=row.primary_exchange,
            secondary_exchange=row.secondary_exchange,
            execution_mode=row.execution_mode,
            feasible=row.feasible,
            rank=row.rank,
            as_of_time=row.as_of_time,
            evaluated_at=row.evaluated_at,
            gross_edge_bps=row.gross_edge_bps,
            net_edge_bps=row.net_edge_bps,
            fee_bps=row.fee_bps,
            slippage_bps=row.slippage_bps,
            funding_edge_bps=row.funding_edge_bps,
            estimated_profit_quote=row.estimated_profit_quote,
            reference_notional=row.reference_notional,
            reasons=[
                ArbitrageReasonResponse(
                    code=reason["code"],
                    message=reason["message"],
                    metric=reason["metric"],
                    value=float(reason["value"]),
                    threshold=float(reason["threshold"]),
                    comparison=reason["comparison"],
                )
                for reason in row.reasons
            ],
            legs=[
                ArbitrageLegResponse(
                    exchange=leg["exchange"],
                    symbol=leg["symbol"],
                    market_type=leg["market_type"],
                    side=leg["side"],
                    reference_price=Decimal(leg["reference_price"]),
                    fee_bps=Decimal(leg["fee_bps"]),
                    slippage_bps=Decimal(leg["slippage_bps"]),
                    role=leg["role"],
                )
                for leg in row.legs
            ],
            metadata={key: str(value) for key, value in row.metadata_json.items()},
        )
        for row in rows
    ]
