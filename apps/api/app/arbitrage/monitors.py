from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.arbitrage.math import adverse_conversion_rate, estimated_profit_quote, fee_adjusted_spread_bps, funding_edge_bps, quantize_bps
from app.arbitrage.types import ArbitrageLeg, ArbitrageOpportunityCandidate, ArbitrageReason, FundingSnapshot, QuoteSnapshot


STABLE_START_ASSETS = {"USDT", "USDC", "BUSD"}
ZERO = Decimal("0")


@dataclass(frozen=True)
class ArbitrageMonitorSettings:
    reference_notional: Decimal
    min_net_edge_bps: Decimal
    max_funding_age_seconds: int
    funding_horizon_hours: Decimal
    spot_fee_bps: Decimal
    spot_slippage_bps: Decimal
    futures_fee_bps: Decimal
    futures_slippage_bps: Decimal


def find_perp_spot_funding_arbitrage(
    *,
    quotes: list[QuoteSnapshot],
    funding_by_instrument: dict[int, FundingSnapshot],
    settings: ArbitrageMonitorSettings,
) -> list[ArbitrageOpportunityCandidate]:
    spot_quotes = [quote for quote in quotes if quote.market_type == "spot" and quote.best_ask_price and quote.best_bid_price]
    perp_quotes = [quote for quote in quotes if quote.market_type == "futures" and quote.best_ask_price and quote.best_bid_price]
    spot_by_pair: dict[tuple[str, str], list[QuoteSnapshot]] = defaultdict(list)
    perp_by_pair: dict[tuple[str, str], list[QuoteSnapshot]] = defaultdict(list)

    for quote in spot_quotes:
        spot_by_pair[(quote.base_asset, quote.quote_asset)].append(quote)
    for quote in perp_quotes:
        perp_by_pair[(quote.base_asset, quote.quote_asset)].append(quote)

    opportunities: list[ArbitrageOpportunityCandidate] = []
    funding_cutoff = datetime.now(timezone.utc) - timedelta(seconds=settings.max_funding_age_seconds)

    for pair_key, pair_spot_quotes in spot_by_pair.items():
        pair_perp_quotes = perp_by_pair.get(pair_key, [])
        if not pair_perp_quotes:
            continue

        for spot_quote in pair_spot_quotes:
            for perp_quote in pair_perp_quotes:
                funding = funding_by_instrument.get(perp_quote.instrument_id)
                if funding is None or funding.funding_time < funding_cutoff:
                    continue

                opportunities.extend(
                    _build_funding_candidates(
                        spot_quote=spot_quote,
                        perp_quote=perp_quote,
                        funding=funding,
                        settings=settings,
                    )
                )
    return opportunities


def find_cross_exchange_spread_arbitrage(
    *,
    quotes: list[QuoteSnapshot],
    settings: ArbitrageMonitorSettings,
) -> list[ArbitrageOpportunityCandidate]:
    grouped: dict[tuple[str, str, str], list[QuoteSnapshot]] = defaultdict(list)
    for quote in quotes:
        if quote.best_bid_price is None or quote.best_ask_price is None:
            continue
        grouped[(quote.base_asset, quote.quote_asset, quote.market_type)].append(quote)

    opportunities: list[ArbitrageOpportunityCandidate] = []
    for (base_asset, quote_asset, market_type), pair_quotes in grouped.items():
        if len(pair_quotes) < 2:
            continue
        for buy_quote in pair_quotes:
            for sell_quote in pair_quotes:
                if buy_quote.exchange_code == sell_quote.exchange_code:
                    continue
                fee_bps = (
                    (settings.spot_fee_bps * Decimal("2"))
                    if market_type == "spot"
                    else (settings.futures_fee_bps * Decimal("2"))
                )
                slippage_bps = (
                    (settings.spot_slippage_bps * Decimal("2"))
                    if market_type == "spot"
                    else (settings.futures_slippage_bps * Decimal("2"))
                )
                gross_edge_bps, net_edge_bps = fee_adjusted_spread_bps(
                    buy_price=buy_quote.best_ask_price,
                    sell_price=sell_quote.best_bid_price,
                    fee_bps=fee_bps,
                    slippage_bps=slippage_bps,
                )
                if gross_edge_bps <= ZERO:
                    continue
                feasible = net_edge_bps >= settings.min_net_edge_bps
                opportunities.append(
                    ArbitrageOpportunityCandidate(
                        opportunity_key=(
                            f"cross-exchange:{market_type}:{base_asset}{quote_asset}:{buy_quote.exchange_code}:{sell_quote.exchange_code}"
                        ),
                        opportunity_type="cross_exchange_spread",
                        symbol=f"{base_asset}{quote_asset}",
                        path=f"{buy_quote.exchange_code}->{sell_quote.exchange_code}",
                        direction="buy_low_sell_high",
                        primary_exchange=buy_quote.exchange_code,
                        secondary_exchange=sell_quote.exchange_code,
                        execution_mode="paper",
                        feasible=feasible,
                        as_of_time=min(buy_quote.event_time, sell_quote.event_time),
                        gross_edge_bps=gross_edge_bps,
                        net_edge_bps=net_edge_bps,
                        fee_bps=fee_bps,
                        slippage_bps=slippage_bps,
                        funding_edge_bps=ZERO,
                        estimated_profit_quote=estimated_profit_quote(notional=settings.reference_notional, net_edge_bps=net_edge_bps),
                        reference_notional=settings.reference_notional,
                        reasons=_feasibility_reasons(
                            feasible=feasible,
                            net_edge=net_edge_bps,
                            threshold=settings.min_net_edge_bps,
                        ),
                        legs=[
                            ArbitrageLeg(
                                exchange=buy_quote.exchange_code,
                                symbol=buy_quote.symbol,
                                market_type=market_type,
                                side="buy",
                                reference_price=buy_quote.best_ask_price,
                                fee_bps=settings.spot_fee_bps if market_type == "spot" else settings.futures_fee_bps,
                                slippage_bps=settings.spot_slippage_bps if market_type == "spot" else settings.futures_slippage_bps,
                                role="entry",
                            ),
                            ArbitrageLeg(
                                exchange=sell_quote.exchange_code,
                                symbol=sell_quote.symbol,
                                market_type=market_type,
                                side="sell",
                                reference_price=sell_quote.best_bid_price,
                                fee_bps=settings.spot_fee_bps if market_type == "spot" else settings.futures_fee_bps,
                                slippage_bps=settings.spot_slippage_bps if market_type == "spot" else settings.futures_slippage_bps,
                                role="exit",
                            ),
                        ],
                        metadata={
                            "base_asset": base_asset,
                            "quote_asset": quote_asset,
                        },
                    )
                )
    return opportunities


def find_triangular_arbitrage(
    *,
    quotes: list[QuoteSnapshot],
    settings: ArbitrageMonitorSettings,
) -> list[ArbitrageOpportunityCandidate]:
    spot_quotes = [quote for quote in quotes if quote.market_type == "spot" and quote.best_bid_price and quote.best_ask_price]
    quotes_by_exchange: dict[str, list[QuoteSnapshot]] = defaultdict(list)
    for quote in spot_quotes:
        quotes_by_exchange[quote.exchange_code].append(quote)

    opportunities: list[ArbitrageOpportunityCandidate] = []
    for exchange_code, exchange_quotes in quotes_by_exchange.items():
        graph = _build_currency_graph(exchange_quotes, settings)
        seen: set[str] = set()
        for start_asset in STABLE_START_ASSETS:
            neighbors = graph.get(start_asset, {})
            for middle_one in neighbors:
                for middle_two in graph.get(middle_one, {}):
                    if middle_two == start_asset:
                        continue
                    if start_asset not in graph.get(middle_two, {}):
                        continue
                    canonical = _canonical_cycle(exchange_code, (start_asset, middle_one, middle_two))
                    if canonical in seen:
                        continue
                    seen.add(canonical)
                    leg_one = graph[start_asset][middle_one]
                    leg_two = graph[middle_one][middle_two]
                    leg_three = graph[middle_two][start_asset]
                    gross_multiplier = leg_one["raw_rate"] * leg_two["raw_rate"] * leg_three["raw_rate"]
                    net_multiplier = leg_one["net_rate"] * leg_two["net_rate"] * leg_three["net_rate"]
                    gross_edge_bps = quantize_bps((gross_multiplier - Decimal("1")) * Decimal("10000"))
                    net_edge_bps = quantize_bps((net_multiplier - Decimal("1")) * Decimal("10000"))
                    if gross_edge_bps <= ZERO:
                        continue
                    fee_bps = settings.spot_fee_bps * Decimal("3")
                    slippage_bps = settings.spot_slippage_bps * Decimal("3")
                    feasible = net_edge_bps >= settings.min_net_edge_bps
                    opportunities.append(
                        ArbitrageOpportunityCandidate(
                            opportunity_key=f"triangular:{exchange_code}:{start_asset}:{middle_one}:{middle_two}",
                            opportunity_type="triangular_spot",
                            symbol=None,
                            path=f"{start_asset}->{middle_one}->{middle_two}->{start_asset}",
                            direction="cycle",
                            primary_exchange=exchange_code,
                            secondary_exchange=None,
                            execution_mode="paper",
                            feasible=feasible,
                            as_of_time=min(leg_one["quote"].event_time, leg_two["quote"].event_time, leg_three["quote"].event_time),
                            gross_edge_bps=gross_edge_bps,
                            net_edge_bps=net_edge_bps,
                            fee_bps=fee_bps,
                            slippage_bps=slippage_bps,
                            funding_edge_bps=ZERO,
                            estimated_profit_quote=estimated_profit_quote(notional=settings.reference_notional, net_edge_bps=net_edge_bps),
                            reference_notional=settings.reference_notional,
                            reasons=_feasibility_reasons(
                                feasible=feasible,
                                net_edge=net_edge_bps,
                                threshold=settings.min_net_edge_bps,
                            ),
                            legs=[leg_one["leg"], leg_two["leg"], leg_three["leg"]],
                            metadata={"start_asset": start_asset},
                        )
                    )
    return opportunities


def _build_funding_candidates(
    *,
    spot_quote: QuoteSnapshot,
    perp_quote: QuoteSnapshot,
    funding: FundingSnapshot,
    settings: ArbitrageMonitorSettings,
) -> list[ArbitrageOpportunityCandidate]:
    fee_bps = (settings.spot_fee_bps * Decimal("2")) + (settings.futures_fee_bps * Decimal("2"))
    slippage_bps = (settings.spot_slippage_bps * Decimal("2")) + (settings.futures_slippage_bps * Decimal("2"))
    direction = "long_spot_short_perp" if funding.funding_rate >= ZERO else "long_perp_short_spot"
    if direction == "long_spot_short_perp":
        buy_price = spot_quote.best_ask_price
        sell_price = perp_quote.best_bid_price
        gross_edge_bps, _net_spread = fee_adjusted_spread_bps(
            buy_price=buy_price,
            sell_price=sell_price,
            fee_bps=ZERO,
            slippage_bps=ZERO,
        )
        funding_bps = funding_edge_bps(
            funding_rate=funding.funding_rate,
            horizon_hours=settings.funding_horizon_hours,
        )
        net_edge_bps = quantize_bps(gross_edge_bps + funding_bps - fee_bps - slippage_bps)
        feasible = net_edge_bps >= settings.min_net_edge_bps
        return [
            ArbitrageOpportunityCandidate(
                opportunity_key=(
                    f"perp-spot-funding:{direction}:{spot_quote.exchange_code}:{perp_quote.exchange_code}:{spot_quote.symbol}"
                ),
                opportunity_type="perp_spot_funding",
                symbol=spot_quote.symbol,
                path=f"{spot_quote.symbol}:{spot_quote.exchange_code}->{perp_quote.exchange_code}",
                direction=direction,
                primary_exchange=spot_quote.exchange_code,
                secondary_exchange=perp_quote.exchange_code,
                execution_mode="paper",
                feasible=feasible,
                as_of_time=min(spot_quote.event_time, perp_quote.event_time, funding.funding_time),
                gross_edge_bps=gross_edge_bps,
                net_edge_bps=net_edge_bps,
                fee_bps=fee_bps,
                slippage_bps=slippage_bps,
                funding_edge_bps=funding_bps,
                estimated_profit_quote=estimated_profit_quote(notional=settings.reference_notional, net_edge_bps=net_edge_bps),
                reference_notional=settings.reference_notional,
                reasons=_feasibility_reasons(
                    feasible=feasible,
                    net_edge=net_edge_bps,
                    threshold=settings.min_net_edge_bps,
                ),
                legs=[
                    ArbitrageLeg(
                        exchange=spot_quote.exchange_code,
                        symbol=spot_quote.symbol,
                        market_type="spot",
                        side="buy",
                        reference_price=buy_price,
                        fee_bps=settings.spot_fee_bps,
                        slippage_bps=settings.spot_slippage_bps,
                        role="hedge_leg",
                    ),
                    ArbitrageLeg(
                        exchange=perp_quote.exchange_code,
                        symbol=perp_quote.symbol,
                        market_type="futures",
                        side="sell",
                        reference_price=sell_price,
                        fee_bps=settings.futures_fee_bps,
                        slippage_bps=settings.futures_slippage_bps,
                        role="carry_leg",
                    ),
                ],
                metadata={
                    "funding_rate": str(funding.funding_rate),
                    "funding_time": funding.funding_time.isoformat(),
                },
            )
        ]

    buy_price = perp_quote.best_ask_price
    sell_price = spot_quote.best_bid_price
    gross_edge_bps, _net_spread = fee_adjusted_spread_bps(
        buy_price=buy_price,
        sell_price=sell_price,
        fee_bps=ZERO,
        slippage_bps=ZERO,
    )
    funding_bps = funding_edge_bps(
        funding_rate=abs(funding.funding_rate),
        horizon_hours=settings.funding_horizon_hours,
    )
    net_edge_bps = quantize_bps(gross_edge_bps + funding_bps - fee_bps - slippage_bps)
    reasons = _feasibility_reasons(
        feasible=False,
        net_edge=net_edge_bps,
        threshold=settings.min_net_edge_bps,
    ) + [
        ArbitrageReason(
            code="spot_short_borrow_unmodeled",
            message="Spot short borrow cost is not modeled for live feasibility.",
            metric="borrow_model",
            value=0.0,
            threshold=1.0,
            comparison="available",
        )
    ]
    return [
        ArbitrageOpportunityCandidate(
            opportunity_key=(
                f"perp-spot-funding:{direction}:{perp_quote.exchange_code}:{spot_quote.exchange_code}:{perp_quote.symbol}"
            ),
            opportunity_type="perp_spot_funding",
            symbol=perp_quote.symbol,
            path=f"{perp_quote.symbol}:{perp_quote.exchange_code}->{spot_quote.exchange_code}",
            direction=direction,
            primary_exchange=perp_quote.exchange_code,
            secondary_exchange=spot_quote.exchange_code,
            execution_mode="paper",
            feasible=False,
            as_of_time=min(spot_quote.event_time, perp_quote.event_time, funding.funding_time),
            gross_edge_bps=gross_edge_bps,
            net_edge_bps=net_edge_bps,
            fee_bps=fee_bps,
            slippage_bps=slippage_bps,
            funding_edge_bps=funding_bps,
            estimated_profit_quote=estimated_profit_quote(notional=settings.reference_notional, net_edge_bps=net_edge_bps),
            reference_notional=settings.reference_notional,
            reasons=reasons,
            legs=[
                ArbitrageLeg(
                    exchange=perp_quote.exchange_code,
                    symbol=perp_quote.symbol,
                    market_type="futures",
                    side="buy",
                    reference_price=buy_price,
                    fee_bps=settings.futures_fee_bps,
                    slippage_bps=settings.futures_slippage_bps,
                    role="carry_leg",
                ),
                ArbitrageLeg(
                    exchange=spot_quote.exchange_code,
                    symbol=spot_quote.symbol,
                    market_type="spot",
                    side="sell",
                    reference_price=sell_price,
                    fee_bps=settings.spot_fee_bps,
                    slippage_bps=settings.spot_slippage_bps,
                    role="hedge_leg",
                ),
            ],
            metadata={
                "funding_rate": str(funding.funding_rate),
                "funding_time": funding.funding_time.isoformat(),
            },
        )
    ]


def _build_currency_graph(exchange_quotes: list[QuoteSnapshot], settings: ArbitrageMonitorSettings) -> dict[str, dict[str, dict[str, object]]]:
    graph: dict[str, dict[str, dict[str, object]]] = defaultdict(dict)
    for quote in exchange_quotes:
        if quote.best_bid_price and quote.best_bid_price > ZERO:
            graph[quote.base_asset][quote.quote_asset] = {
                "raw_rate": quote.best_bid_price,
                "net_rate": adverse_conversion_rate(
                    price=quote.best_bid_price,
                    fee_bps=settings.spot_fee_bps,
                    slippage_bps=settings.spot_slippage_bps,
                    invert=False,
                ),
                "quote": quote,
                "leg": ArbitrageLeg(
                    exchange=quote.exchange_code,
                    symbol=quote.symbol,
                    market_type="spot",
                    side="sell",
                    reference_price=quote.best_bid_price,
                    fee_bps=settings.spot_fee_bps,
                    slippage_bps=settings.spot_slippage_bps,
                    role=f"{quote.base_asset}_to_{quote.quote_asset}",
                ),
            }
        if quote.best_ask_price and quote.best_ask_price > ZERO:
            graph[quote.quote_asset][quote.base_asset] = {
                "raw_rate": Decimal("1") / quote.best_ask_price,
                "net_rate": adverse_conversion_rate(
                    price=quote.best_ask_price,
                    fee_bps=settings.spot_fee_bps,
                    slippage_bps=settings.spot_slippage_bps,
                    invert=True,
                ),
                "quote": quote,
                "leg": ArbitrageLeg(
                    exchange=quote.exchange_code,
                    symbol=quote.symbol,
                    market_type="spot",
                    side="buy",
                    reference_price=quote.best_ask_price,
                    fee_bps=settings.spot_fee_bps,
                    slippage_bps=settings.spot_slippage_bps,
                    role=f"{quote.quote_asset}_to_{quote.base_asset}",
                ),
            }
    return graph


def _canonical_cycle(exchange_code: str, cycle_assets: tuple[str, str, str]) -> str:
    rotations = [cycle_assets[index:] + cycle_assets[:index] for index in range(len(cycle_assets))]
    reversed_cycle = tuple(reversed(cycle_assets))
    rotations.extend(reversed_cycle[index:] + reversed_cycle[:index] for index in range(len(reversed_cycle)))
    normalized = min("->".join(rotation) for rotation in rotations)
    return f"{exchange_code}:{normalized}"


def _feasibility_reasons(
    *,
    feasible: bool,
    net_edge: Decimal,
    threshold: Decimal,
) -> list[ArbitrageReason]:
    if feasible:
        return []
    return [
        ArbitrageReason(
            code="min_net_edge_not_met",
            message="Net edge does not clear the configured minimum threshold.",
            metric="net_edge_bps",
            value=float(net_edge),
            threshold=float(threshold),
            comparison=">=",
        )
    ]
