from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Dict, List

from app.services.adapters.interfaces import (
    AssetDescriptor,
    BinanceAdapter,
    BridgeFlow,
    ChainMetric,
    CoinGeckoAdapter,
    CoinGlassAdapter,
    DefiLlamaAdapter,
    DerivativesSnapshot,
    DuneAdapter,
    FlowSnapshot,
    GlassnodeAdapter,
    NarrativeHeat,
    OhlcvPoint,
    OrderbookSnapshot,
    ProtocolMetric,
    SectorMetric,
    TickerSnapshot,
)
from app.services.adapters.live_support import (
    LIVE_ASSETS,
    SECTOR_CATEGORY_IDS,
    TRACKED_CHAINS,
    LiveDataContext,
    build_asset_descriptor,
    clamp,
    display_chain_name,
    latest_zscore,
    min_max_scale,
    percent_change,
    percentile_rank,
)


def _to_float(value: object, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _pair_from_symbol(context: LiveDataContext, symbol: str) -> str:
    return context.asset_meta(symbol).pair


class LiveBinanceAdapter(BinanceAdapter):
    def __init__(self, context: LiveDataContext) -> None:
        self.context = context

    def get_assets(self) -> List[AssetDescriptor]:
        market_map = self.context.get_coin_market_map()
        rows = []
        for meta in LIVE_ASSETS:
            ticker = self.context.get_binance_ticker(meta.pair)
            rows.append(
                build_asset_descriptor(
                    meta,
                    market_map.get(meta.coingecko_id, {}),
                    last_price=_to_float(ticker.get("lastPrice")) * meta.price_multiplier,
                )
            )
        return rows

    def get_tickers(self) -> List[TickerSnapshot]:
        rows = []
        for meta in LIVE_ASSETS:
            ticker = self.context.get_binance_ticker(meta.pair)
            rows.append(
                TickerSnapshot(
                    symbol=meta.symbol,
                    price=_to_float(ticker.get("lastPrice")) * meta.price_multiplier,
                    change_24h=_to_float(ticker.get("priceChangePercent")),
                    volume_24h=_to_float(ticker.get("quoteVolume")),
                )
            )
        return rows

    def get_ohlcv(self, symbol: str, timeframe: str, venue: str) -> List[OhlcvPoint]:
        meta = self.context.asset_meta(symbol)
        interval = {"15m": "15m", "1h": "1h", "4h": "4h", "1d": "1d"}.get(timeframe, "1h")
        rows = self.context.get_binance_klines(meta.pair, interval=interval, limit=48)
        points: List[OhlcvPoint] = []
        for row in rows:
            points.append(
                OhlcvPoint(
                    ts=datetime.fromtimestamp(int(row[0]) / 1000.0, tz=timezone.utc),
                    open=_to_float(row[1]) * meta.price_multiplier,
                    high=_to_float(row[2]) * meta.price_multiplier,
                    low=_to_float(row[3]) * meta.price_multiplier,
                    close=_to_float(row[4]) * meta.price_multiplier,
                    volume=_to_float(row[7]),
                )
            )
        return points

    def get_orderbook(self, symbol: str) -> OrderbookSnapshot:
        meta = self.context.asset_meta(symbol)
        book = self.context.get_binance_depth(meta.pair, limit=50)
        bids = [(_to_float(price), _to_float(qty)) for price, qty in book.get("bids", [])]
        asks = [(_to_float(price), _to_float(qty)) for price, qty in book.get("asks", [])]
        if not bids or not asks:
            return OrderbookSnapshot(symbol=symbol, bid_depth_1pct=0.0, ask_depth_1pct=0.0, imbalance_1pct=0.0, spread_bps=0.0)

        best_bid_raw = bids[0][0]
        best_ask_raw = asks[0][0]
        mid_raw = (best_bid_raw + best_ask_raw) / 2.0
        lower_bound = mid_raw * 0.99
        upper_bound = mid_raw * 1.01

        bid_depth = sum(price * qty for price, qty in bids if price >= lower_bound)
        ask_depth = sum(price * qty for price, qty in asks if price <= upper_bound)
        imbalance = 0.0
        if (bid_depth + ask_depth) > 0:
            imbalance = (bid_depth - ask_depth) / (bid_depth + ask_depth)

        return OrderbookSnapshot(
            symbol=symbol,
            bid_depth_1pct=round(bid_depth, 2),
            ask_depth_1pct=round(ask_depth, 2),
            imbalance_1pct=round(imbalance, 4),
            spread_bps=round(((best_ask_raw - best_bid_raw) / mid_raw) * 10_000.0, 3),
        )


class LiveCoinGlassAdapter(CoinGlassAdapter):
    def __init__(self, context: LiveDataContext) -> None:
        self.context = context

    def get_derivatives(self, symbol: str) -> DerivativesSnapshot:
        meta = self.context.asset_meta(symbol)
        ticker = self.context.get_binance_ticker(meta.pair)
        oi_history = self.context.get_open_interest_history(meta.pair, limit=30)
        funding_history = self.context.get_funding_history(meta.pair, limit=21)
        long_short_history = self.context.get_long_short_history(meta.pair, limit=30)
        taker_history = self.context.get_taker_ratio_history(meta.pair, limit=30)
        klines = self.context.get_binance_klines(meta.pair, interval="1h", limit=2)

        latest_oi = oi_history[-1] if oi_history else {}
        current_oi_usd = _to_float(latest_oi.get("sumOpenInterestValue"))
        oi_values = [_to_float(item.get("sumOpenInterestValue")) for item in oi_history]
        oi_z = latest_zscore(oi_values)

        latest_funding = funding_history[-1] if funding_history else {}
        funding_rate = _to_float(latest_funding.get("fundingRate"))
        funding_values = [_to_float(item.get("fundingRate")) for item in funding_history]

        latest_ratio = long_short_history[-1] if long_short_history else {}
        long_short_ratio = _to_float(latest_ratio.get("longShortRatio"), default=1.0)
        ratio_values = [_to_float(item.get("longShortRatio"), default=1.0) for item in long_short_history]

        latest_taker = taker_history[-1] if taker_history else {}
        buy_sell_ratio = _to_float(latest_taker.get("buySellRatio"), default=1.0)
        taker_imbalance = clamp((buy_sell_ratio - 1.0) * 2.5, -1.0, 1.0)

        low_24h = _to_float(ticker.get("lowPrice"))
        high_24h = _to_float(ticker.get("highPrice"))
        last_price = _to_float(ticker.get("lastPrice"))
        price_range = max(high_24h - low_24h, 1e-9)
        distance_to_nearest_extreme = min(abs(last_price - low_24h), abs(high_24h - last_price))
        liquidation_proximity = clamp(100.0 - ((distance_to_nearest_extreme / price_range) * 100.0))

        if len(klines) >= 2:
            prev_close = _to_float(klines[-2][4], default=last_price)
            current_open = _to_float(klines[-1][1], default=last_price)
            current_high = _to_float(klines[-1][2], default=last_price)
            current_low = _to_float(klines[-1][3], default=last_price)
            current_close = _to_float(klines[-1][4], default=last_price)
        else:
            prev_close = current_open = current_high = current_low = current_close = last_price

        return_1h = percent_change(current_close, prev_close)
        range_1h = (current_high - current_low) / max(current_open, 1e-9)
        liquidation_base = current_oi_usd * max(0.0015, min(0.012, range_1h * 1.8))
        long_bias = max(0.0, long_short_ratio - 1.0)
        short_bias = max(0.0, 1.0 - long_short_ratio)

        if return_1h < 0:
            long_liq = liquidation_base * (1.0 + long_bias)
            short_liq = liquidation_base * max(0.35, 0.75 - short_bias)
        else:
            long_liq = liquidation_base * max(0.35, 0.75 - long_bias)
            short_liq = liquidation_base * (1.0 + short_bias)

        crowding_percentile = clamp(
            (
                percentile_rank(funding_rate, funding_values)
                + percentile_rank(current_oi_usd, oi_values)
                + percentile_rank(long_short_ratio, ratio_values)
            )
            / 3.0
        )

        return DerivativesSnapshot(
            symbol=symbol,
            funding_rate=round(funding_rate, 6),
            open_interest=round(current_oi_usd, 2),
            open_interest_z=round(oi_z, 3),
            long_short_ratio=round(long_short_ratio, 3),
            long_liq_1h=round(long_liq, 2),
            short_liq_1h=round(short_liq, 2),
            crowding_percentile=round(crowding_percentile, 2),
            liquidation_proximity=round(liquidation_proximity, 2),
            taker_imbalance=round(taker_imbalance, 4),
        )


class LiveCoinGeckoAdapter(CoinGeckoAdapter):
    def __init__(self, context: LiveDataContext) -> None:
        self.context = context

    def get_market_caps(self) -> List[TickerSnapshot]:
        rows = []
        for meta in LIVE_ASSETS:
            market = self.context.get_coin_market_map().get(meta.coingecko_id, {})
            rows.append(
                TickerSnapshot(
                    symbol=meta.symbol,
                    price=_to_float(market.get("current_price")),
                    change_24h=_to_float(market.get("price_change_percentage_24h")),
                    volume_24h=_to_float(market.get("total_volume")),
                )
            )
        return rows

    def get_sector_metrics(self) -> List[SectorMetric]:
        categories = self.context.get_category_map()
        market_map = self.context.get_coin_market_map()
        btc_change = _to_float(market_map.get("bitcoin", {}).get("price_change_percentage_24h"))
        protocol_sector = self.context.get_protocol_sector_aggregates()
        perp_sector = self.context.get_sector_open_interest_ratio()

        raw_rs: Dict[str, float] = {}
        raw_volume: Dict[str, float] = {}
        raw_tvl: Dict[str, float] = {}
        raw_fees: Dict[str, float] = {}
        raw_perp: Dict[str, float] = {}

        for sector, category_id in SECTOR_CATEGORY_IDS.items():
            category = categories.get(category_id, {})
            market_cap = _to_float(category.get("market_cap"))
            volume_24h = _to_float(category.get("volume_24h"))
            market_cap_change = _to_float(category.get("market_cap_change_24h"))
            protocol = protocol_sector.get(sector, {})

            raw_rs[sector] = market_cap_change - btc_change
            raw_volume[sector] = volume_24h / max(market_cap, 1.0)
            raw_tvl[sector] = _to_float(protocol.get("change_7d"), default=market_cap_change)
            raw_fees[sector] = _to_float(protocol.get("change_1d"), default=market_cap_change)
            raw_perp[sector] = perp_sector.get(sector, 0.0)

        rs_scores = min_max_scale(raw_rs)
        volume_scores = min_max_scale(raw_volume)
        tvl_scores = min_max_scale(raw_tvl)
        fee_scores = min_max_scale(raw_fees)
        perp_scores = min_max_scale(raw_perp)

        return [
            SectorMetric(
                name=sector,
                rs_vs_btc=round(rs_scores.get(sector, 50.0), 2),
                volume_acceleration=round(volume_scores.get(sector, 50.0), 2),
                tvl_growth=round(tvl_scores.get(sector, 50.0), 2),
                fees_growth=round(fee_scores.get(sector, 50.0), 2),
                perp_participation=round(perp_scores.get(sector, 50.0), 2),
            )
            for sector in SECTOR_CATEGORY_IDS
        ]


class LiveDefiLlamaAdapter(DefiLlamaAdapter):
    def __init__(self, context: LiveDataContext) -> None:
        self.context = context

    def get_chain_metrics(self) -> List[ChainMetric]:
        chains = {row["name"]: row for row in self.context.get_llama_chains() if row.get("name") in TRACKED_CHAINS}
        stablecoins = self.context.get_stablecoin_chain_totals()
        protocols = self.context.get_protocol_chain_aggregates()

        raw_tvl: Dict[str, float] = {}
        raw_flow: Dict[str, float] = {}
        raw_volume: Dict[str, float] = {}
        raw_fees: Dict[str, float] = {}
        raw_stable: Dict[str, float] = {}

        for chain in TRACKED_CHAINS:
            chain_row = chains.get(chain, {})
            stable = stablecoins.get(chain, {})
            protocol = protocols.get(chain, {})

            current_stable = _to_float(stable.get("current"))
            prev_day = _to_float(stable.get("prev_day"))
            raw_tvl[chain] = math.log10(max(_to_float(chain_row.get("tvl")), 1.0))
            raw_flow[chain] = current_stable - prev_day
            raw_volume[chain] = math.log10(max(_to_float(protocol.get("tvl")), 1.0))
            raw_fees[chain] = (_to_float(protocol.get("change_1d")) * 0.65) + (_to_float(protocol.get("change_7d")) * 0.35)
            raw_stable[chain] = math.log10(max(current_stable, 1.0))

        tvl_scores = min_max_scale(raw_tvl)
        flow_scores = min_max_scale(raw_flow)
        volume_scores = min_max_scale(raw_volume)
        fee_scores = min_max_scale(raw_fees)
        stable_scores = min_max_scale(raw_stable)

        rows = []
        for chain in TRACKED_CHAINS:
            stable = stablecoins.get(chain, {})
            protocol = protocols.get(chain, {})
            current_stable = _to_float(stable.get("current"))
            prev_day = _to_float(stable.get("prev_day"))
            rows.append(
                ChainMetric(
                    name=display_chain_name(chain),
                    tvl_score=round(tvl_scores.get(chain, 50.0), 2),
                    flow_score=round(flow_scores.get(chain, 50.0), 2),
                    volume_score=round(volume_scores.get(chain, 50.0), 2),
                    fees_score=round(fee_scores.get(chain, 50.0), 2),
                    stablecoin_score=round(stable_scores.get(chain, 50.0), 2),
                    stablecoin_flow=round(current_stable - prev_day, 2),
                    tvl_delta_7d=round(_to_float(protocol.get("change_7d")), 2),
                )
            )
        return rows

    def get_protocol_leaders(self, metric: str, period: str) -> List[ProtocolMetric]:
        delta_key = "change_7d" if period == "7d" else "change_1d"
        rows: List[ProtocolMetric] = []
        for row in self.context.get_llama_protocols():
            category = str(row.get("category") or "")
            if category == "CEX":
                continue
            chains = [display_chain_name(chain) for chain in row.get("chains", []) if chain in TRACKED_CHAINS]
            if not chains:
                continue
            tvl = _to_float(row.get("tvl"))
            if tvl <= 0:
                continue
            rows.append(
                ProtocolMetric(
                    protocol=str(row.get("name") or "Unknown"),
                    chain=chains[0],
                    sector=category,
                    metric_value=round(tvl, 2),
                    metric_delta=round(_to_float(row.get(delta_key)), 2),
                )
            )
        rows.sort(key=lambda item: (item.metric_delta, math.log10(max(item.metric_value, 1.0))), reverse=True)
        return rows[:8]


class LiveDuneAdapter(DuneAdapter):
    def __init__(self, context: LiveDataContext) -> None:
        self.context = context

    def get_bridge_flows(self) -> List[BridgeFlow]:
        stablecoins = self.context.get_stablecoin_chain_totals()
        rows = []
        for chain in TRACKED_CHAINS:
            stable = stablecoins.get(chain, {})
            current = _to_float(stable.get("current"))
            prev_day = _to_float(stable.get("prev_day"))
            delta = current - prev_day
            if abs(delta) < 1_000_000:
                continue
            rows.append(
                BridgeFlow(
                    from_chain="Stablecoins",
                    to_chain=display_chain_name(chain),
                    amount_usd=round(abs(delta), 2),
                    delta_24h=round(percent_change(current, prev_day), 2),
                )
            )
        rows.sort(key=lambda item: item.amount_usd, reverse=True)
        return rows[:6]

    def get_narrative_heat(self) -> List[NarrativeHeat]:
        categories = self.context.get_category_map()
        rows = []
        for sector, category_id in SECTOR_CATEGORY_IDS.items():
            category = categories.get(category_id, {})
            market_cap = _to_float(category.get("market_cap"))
            volume_24h = _to_float(category.get("volume_24h"))
            delta_24h = _to_float(category.get("market_cap_change_24h"))
            volume_ratio = volume_24h / max(market_cap, 1.0)
            intensity = clamp(50.0 + (delta_24h * 8.0) + (math.log10(max(volume_ratio * 10_000, 1.0)) * 10.0))
            rows.append(NarrativeHeat(narrative=sector, intensity=round(intensity, 2), delta_24h=round(delta_24h, 2)))
        rows.sort(key=lambda item: item.intensity, reverse=True)
        return rows


class LiveGlassnodeAdapter(GlassnodeAdapter):
    def __init__(self, context: LiveDataContext) -> None:
        self.context = context

    def get_flows(self, symbol: str) -> FlowSnapshot:
        meta = self.context.asset_meta(symbol)
        ticker = self.context.get_binance_ticker(meta.pair)
        stablecoins = self.context.get_stablecoin_chain_totals()
        chain_name = "Binance" if meta.chain == "BNB Chain" else meta.chain
        stable = stablecoins.get(chain_name, {})
        current_stable = _to_float(stable.get("current"))
        prev_day = _to_float(stable.get("prev_day"))
        stablecoin_delta = current_stable - prev_day

        taker_history = self.context.get_taker_ratio_history(meta.pair, limit=2)
        buy_sell_ratio = _to_float((taker_history[-1] if taker_history else {}).get("buySellRatio"), default=1.0)
        taker_imbalance = clamp((buy_sell_ratio - 1.0) * 2.5, -1.0, 1.0)

        quote_volume = _to_float(ticker.get("quoteVolume"))
        exchange_netflow = -(quote_volume * taker_imbalance * 0.01)
        price_change = _to_float(ticker.get("priceChangePercent"))
        stable_pct = percent_change(current_stable, prev_day)
        accumulation = clamp(50.0 + (stable_pct * 1.8) + (price_change * 2.2) - (abs(taker_imbalance) * 12.0))

        whale_bias = "mixed"
        if stablecoin_delta > 0 and exchange_netflow < 0:
            whale_bias = "accumulating"
        elif stablecoin_delta < 0 and exchange_netflow > 0:
            whale_bias = "distributing"

        return FlowSnapshot(
            symbol=symbol,
            stablecoin_netflow=round(stablecoin_delta, 2),
            exchange_netflow=round(exchange_netflow, 2),
            bridge_inflow=round(max(0.0, stablecoin_delta), 2),
            whale_bias=whale_bias,
            onchain_accumulation=round(accumulation, 2),
        )
