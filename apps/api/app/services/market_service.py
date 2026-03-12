from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List

from fastapi import HTTPException

from app.schemas.alerts import AlertEventResponse, AlertRuleCreate, AlertRuleResponse, WatchlistResponse
from app.schemas.asset import (
    AssetDerivativesResponse,
    AssetDetailResponse,
    AssetFlowsResponse,
    AssetOverviewResponse,
    AssetSignalResponse,
    OhlcvPointResponse,
    OrderbookResponse,
)
from app.schemas.market import (
    BridgeFlowItem,
    CapitalFlowResponse,
    ChainHeatmapItem,
    LiquidationClusterItem,
    MarketOverviewResponse,
    MarketRegimeResponse,
    NarrativeHeatItem,
    OpportunityItem,
    ProtocolLeaderItem,
    RadarResponse,
    RiskItem,
    ScatterPoint,
    SectorHeatmapItem,
)
from app.services.provider_registry import build_provider_bundle
from app.services.signals.engine import SignalEngine


class MarketIntelService:
    def __init__(self) -> None:
        self.providers = build_provider_bundle()
        self.signal_engine = SignalEngine()
        self._alert_rules: List[AlertRuleResponse] = []

    def _asset_lookup(self) -> Dict[str, object]:
        return {asset.symbol: asset for asset in self.providers.binance.get_assets()}

    def _asset_overview(self, symbol: str) -> AssetOverviewResponse:
        assets = self._asset_lookup()
        asset = assets.get(symbol)
        if not asset:
            raise HTTPException(status_code=404, detail=f"Unknown asset {symbol}")

        ticker = next(item for item in self.providers.binance.get_tickers() if item.symbol == symbol)
        derivatives = self.providers.coinglass.get_derivatives(symbol)
        flows = self.providers.glassnode.get_flows(symbol)
        signal = self.signal_engine.compute_asset_signal(symbol, derivatives, flows)
        return AssetOverviewResponse(
            symbol=symbol,
            name=asset.name,
            price=ticker.price,
            change_24h=ticker.change_24h,
            market_cap=asset.market_cap,
            funding_rate=derivatives.funding_rate,
            open_interest=derivatives.open_interest,
            volume_24h=ticker.volume_24h,
            composite_score=float(signal["composite_score"]),
            chain=asset.chain,
            sector=asset.sector,
        )

    def list_assets(self) -> List[AssetOverviewResponse]:
        return [self._asset_overview(asset.symbol) for asset in self.providers.binance.get_assets()]

    def get_asset_overview(self, symbol: str) -> AssetOverviewResponse:
        return self._asset_overview(symbol.upper())

    def get_asset_ohlcv(self, symbol: str, timeframe: str, venue: str) -> List[OhlcvPointResponse]:
        points = self.providers.binance.get_ohlcv(symbol.upper(), timeframe, venue)
        return [
            OhlcvPointResponse(
                ts=point.ts.isoformat(),
                open=point.open,
                high=point.high,
                low=point.low,
                close=point.close,
                volume=point.volume,
            )
            for point in points
        ]

    def get_asset_derivatives(self, symbol: str) -> AssetDerivativesResponse:
        data = self.providers.coinglass.get_derivatives(symbol.upper())
        return AssetDerivativesResponse(
            open_interest=data.open_interest,
            funding_rate=data.funding_rate,
            long_short_ratio=data.long_short_ratio,
            short_liquidations_1h=data.short_liq_1h,
            long_liquidations_1h=data.long_liq_1h,
        )

    def get_asset_flows(self, symbol: str) -> AssetFlowsResponse:
        data = self.providers.glassnode.get_flows(symbol.upper())
        return AssetFlowsResponse(
            stablecoin_netflow=data.stablecoin_netflow,
            exchange_netflow=data.exchange_netflow,
            bridge_inflow=data.bridge_inflow,
            whale_bias=data.whale_bias,
        )

    def get_asset_signals(self, symbol: str, timeframe: str = "1h") -> AssetSignalResponse:
        derivatives = self.providers.coinglass.get_derivatives(symbol.upper())
        flows = self.providers.glassnode.get_flows(symbol.upper())
        signal = self.signal_engine.compute_asset_signal(symbol.upper(), derivatives, flows)
        return AssetSignalResponse(symbol=symbol.upper(), timeframe=timeframe, **signal)

    def get_orderbook(self, symbol: str) -> OrderbookResponse:
        book = self.providers.binance.get_orderbook(symbol.upper())
        return OrderbookResponse(
            bid_depth_1pct=book.bid_depth_1pct,
            ask_depth_1pct=book.ask_depth_1pct,
            imbalance_1pct=book.imbalance_1pct,
            spread_bps=book.spread_bps,
        )

    def get_asset_detail(self, symbol: str, timeframe: str = "1h", venue: str = "binance_perp") -> AssetDetailResponse:
        symbol = symbol.upper()
        return AssetDetailResponse(
            overview=self.get_asset_overview(symbol),
            ohlcv=self.get_asset_ohlcv(symbol, timeframe, venue),
            derivatives=self.get_asset_derivatives(symbol),
            flows=self.get_asset_flows(symbol),
            signal=self.get_asset_signals(symbol, timeframe),
            orderbook=self.get_orderbook(symbol),
        )

    def get_market_regime(self) -> MarketRegimeResponse:
        chain_metrics = self.providers.defillama.get_chain_metrics()
        sector_metrics = self.providers.coingecko.get_sector_metrics()
        btc_signal = self.signal_engine.compute_asset_signal(
            "BTC",
            self.providers.coinglass.get_derivatives("BTC"),
            self.providers.glassnode.get_flows("BTC"),
        )
        regime = self.signal_engine.compute_market_regime(btc_signal, chain_metrics, sector_metrics)
        return MarketRegimeResponse(ts=datetime.now(timezone.utc).isoformat(), **regime)

    def get_opportunities(self) -> List[OpportunityItem]:
        rows: List[OpportunityItem] = []
        for overview in self.list_assets():
            signal = self.get_asset_signals(overview.symbol)
            if signal.composite_score >= 60:
                rows.append(
                    OpportunityItem(
                        symbol=overview.symbol,
                        setup="Accumulation" if signal.accumulation_score >= signal.squeeze_risk_score else "Momentum continuation",
                        score=signal.composite_score,
                        risk="moderate" if signal.crowding_score > 60 else "low",
                        drivers=signal.reasons,
                    )
                )
        rows.sort(key=lambda item: item.score, reverse=True)
        return rows[:5]

    def get_risks(self) -> List[RiskItem]:
        rows: List[RiskItem] = []
        for overview in self.list_assets():
            signal = self.get_asset_signals(overview.symbol)
            rows.append(
                RiskItem(
                    symbol=overview.symbol,
                    setup="Long flush risk" if signal.squeeze_risk_score >= 70 else "Spot exhaustion",
                    score=max(signal.squeeze_risk_score, signal.distribution_score),
                    hazard="Crowded longs" if signal.squeeze_risk_score >= 70 else "Distribution",
                    drivers=signal.reasons,
                )
            )
        rows.sort(key=lambda item: item.score, reverse=True)
        return rows[:5]

    def get_sector_heatmap(self, timeframe: str = "1d") -> List[SectorHeatmapItem]:
        items = []
        for sector in self.providers.coingecko.get_sector_metrics():
            items.append(
                SectorHeatmapItem(
                    name=sector.name,
                    score=self.signal_engine.compute_sector_score(sector),
                    rs_vs_btc=round(sector.rs_vs_btc - 50.0, 2),
                    delta_24h=round(sector.volume_acceleration - 50.0, 2),
                )
            )
        items.sort(key=lambda item: item.score, reverse=True)
        return items

    def get_chain_heatmap(self, timeframe: str = "1d") -> List[ChainHeatmapItem]:
        items = []
        for chain in self.providers.defillama.get_chain_metrics():
            items.append(
                ChainHeatmapItem(
                    name=chain.name,
                    score=self.signal_engine.compute_chain_score(chain),
                    stablecoin_flow=chain.stablecoin_flow,
                    tvl_delta_7d=chain.tvl_delta_7d,
                )
            )
        items.sort(key=lambda item: item.score, reverse=True)
        return items

    def get_protocol_leaders(self, metric: str, period: str) -> List[ProtocolLeaderItem]:
        rows = [
            ProtocolLeaderItem(
                protocol=item.protocol,
                chain=item.chain,
                sector=item.sector,
                metric_value=item.metric_value,
                metric_delta=item.metric_delta,
                score=round(min(100.0, 55 + item.metric_delta * 1.9), 2),
            )
            for item in self.providers.defillama.get_protocol_leaders(metric, period)
        ]
        rows.sort(key=lambda item: item.score, reverse=True)
        return rows

    def get_market_overview(self) -> MarketOverviewResponse:
        return MarketOverviewResponse(
            regime=self.get_market_regime(),
            assets=self.list_assets(),
            opportunities=self.get_opportunities(),
            risks=self.get_risks(),
            sectors=self.get_sector_heatmap(),
            chains=self.get_chain_heatmap(),
        )

    def get_capital_flow_map(self) -> CapitalFlowResponse:
        return CapitalFlowResponse(
            chains=self.get_chain_heatmap(),
            sectors=self.get_sector_heatmap(),
            bridge_flows=[
                BridgeFlowItem(
                    from_chain=item.from_chain,
                    to_chain=item.to_chain,
                    amount_usd=item.amount_usd,
                    delta_24h=item.delta_24h,
                )
                for item in self.providers.dune.get_bridge_flows()
            ],
            protocol_leaders=self.get_protocol_leaders("fees", "7d"),
            narratives=[
                NarrativeHeatItem(
                    narrative=item.narrative,
                    intensity=item.intensity,
                    delta_24h=item.delta_24h,
                )
                for item in self.providers.dune.get_narrative_heat()
            ],
        )

    def get_radar(self) -> RadarResponse:
        scatter: List[ScatterPoint] = []
        clusters: List[LiquidationClusterItem] = []
        for asset in self.providers.binance.get_assets():
            signal = self.get_asset_signals(asset.symbol)
            derivatives = self.providers.coinglass.get_derivatives(asset.symbol)
            scatter.append(
                ScatterPoint(
                    symbol=asset.symbol,
                    funding=derivatives.funding_rate,
                    open_interest_z=derivatives.open_interest_z,
                    liquidation_proximity=derivatives.liquidation_proximity,
                    score=signal.squeeze_risk_score,
                )
            )
            clusters.append(
                LiquidationClusterItem(
                    symbol=asset.symbol,
                    long_liq_1h=derivatives.long_liq_1h,
                    short_liq_1h=derivatives.short_liq_1h,
                    proximity=derivatives.liquidation_proximity,
                    bias="short-squeeze" if derivatives.short_liq_1h > derivatives.long_liq_1h else "long-flush",
                )
            )
        clusters.sort(key=lambda item: item.proximity, reverse=True)
        return RadarResponse(
            scatter=scatter,
            liquidation_clusters=clusters[:6],
            opportunities=self.get_opportunities(),
            risks=self.get_risks(),
        )

    def get_alert_feed(self) -> List[AlertEventResponse]:
        return [
            AlertEventResponse(
                id=1,
                severity="warning",
                title="SOL leverage heating up",
                body="Funding and OI both moved above local z-score thresholds while spot inflow stayed positive.",
                fired_at=datetime.now(timezone.utc).isoformat(),
            ),
            AlertEventResponse(
                id=2,
                severity="info",
                title="Base bridge inflow accelerating",
                body="Ethereum to Base bridge flow is up 18.5% over 24h and stablecoin liquidity remains constructive.",
                fired_at=datetime.now(timezone.utc).isoformat(),
            ),
        ]

    def create_alert_rule(self, payload: AlertRuleCreate) -> AlertRuleResponse:
        rule = AlertRuleResponse(id=len(self._alert_rules) + 1, **payload.model_dump())
        self._alert_rules.append(rule)
        return rule

    def get_watchlist(self, watchlist_id: int) -> WatchlistResponse:
        names = [item.symbol for item in self.providers.binance.get_assets()]
        return WatchlistResponse(id=watchlist_id, name="Core Focus", items=names)

    def build_market_stream_event(self) -> Dict[str, object]:
        regime = self.get_market_regime()
        opportunities = self.get_opportunities()
        return {
            "type": "market_snapshot",
            "ts": datetime.now(timezone.utc).isoformat(),
            "regime": regime.model_dump(),
            "opportunities": [item.model_dump() for item in opportunities[:3]],
        }

    def build_asset_stream_event(self, symbol: str) -> Dict[str, object]:
        signal = self.get_asset_signals(symbol.upper())
        return {
            "type": "asset_signal_update",
            "symbol": signal.symbol,
            "timeframe": signal.timeframe,
            "composite_score": signal.composite_score,
            "squeeze_risk_score": signal.squeeze_risk_score,
            "accumulation_score": signal.accumulation_score,
            "reasons": signal.reasons,
            "ts": datetime.now(timezone.utc).isoformat(),
        }

    def build_alert_stream_event(self) -> Dict[str, object]:
        event = self.get_alert_feed()[0]
        return {"type": "alert", **event.model_dump()}

    def build_watchlist_stream_event(self, watchlist_id: int) -> Dict[str, object]:
        watchlist = self.get_watchlist(watchlist_id)
        return {"type": "watchlist_snapshot", **watchlist.model_dump()}
