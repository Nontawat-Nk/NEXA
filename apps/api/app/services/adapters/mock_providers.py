from __future__ import annotations

import math
import random
from datetime import datetime, timedelta, timezone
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


UNIVERSE: List[AssetDescriptor] = [
    AssetDescriptor("BTC", "Bitcoin", "Bitcoin", "Store of Value", 81650.0, 1610_000_000_000.0),
    AssetDescriptor("ETH", "Ethereum", "Ethereum", "L1", 4210.0, 520_000_000_000.0),
    AssetDescriptor("SOL", "Solana", "Solana", "L1", 212.0, 97_000_000_000.0),
    AssetDescriptor("AAVE", "Aave", "Ethereum", "DeFi", 182.0, 2_900_000_000.0),
    AssetDescriptor("ONDO", "Ondo Finance", "Ethereum", "RWA", 1.48, 2_100_000_000.0),
    AssetDescriptor("FET", "Fetch.ai", "Ethereum", "AI", 3.15, 7_500_000_000.0),
    AssetDescriptor("PEPE", "Pepe", "Ethereum", "Meme", 0.0000122, 5_100_000_000.0),
]


def _symbol_seed(symbol: str) -> int:
    return sum(ord(char) for char in symbol)


def _wave(symbol: str, scale: float = 1.0, bias: float = 0.0) -> float:
    now = datetime.now(timezone.utc)
    phase = now.hour + (now.minute / 60.0) + (_symbol_seed(symbol) % 11)
    return bias + (math.sin(phase / 2.4) * scale)


def _pct(symbol: str, scale: float, bias: float = 0.0) -> float:
    return round(_wave(symbol, scale=scale, bias=bias), 4)


class MockBinanceAdapter(BinanceAdapter):
    def get_assets(self) -> List[AssetDescriptor]:
        return UNIVERSE

    def get_tickers(self) -> List[TickerSnapshot]:
        tickers: List[TickerSnapshot] = []
        for asset in UNIVERSE:
            drift = 1 + _pct(asset.symbol, scale=0.035)
            volume = asset.market_cap * (0.022 + abs(_pct(asset.symbol, scale=0.008)))
            tickers.append(
                TickerSnapshot(
                    symbol=asset.symbol,
                    price=round(asset.base_price * drift, 6),
                    change_24h=round(_pct(asset.symbol, scale=8.8), 2),
                    volume_24h=round(volume, 2),
                )
            )
        return tickers

    def get_ohlcv(self, symbol: str, timeframe: str, venue: str) -> List[OhlcvPoint]:
        asset = next(item for item in UNIVERSE if item.symbol == symbol)
        bucket_minutes = {"15m": 15, "1h": 60, "4h": 240}.get(timeframe, 60)
        base_price = asset.base_price * (1 + _pct(symbol, scale=0.02))
        start = datetime.now(timezone.utc) - timedelta(minutes=bucket_minutes * 48)
        rng = random.Random(f"{symbol}:{timeframe}:{venue}")
        points: List[OhlcvPoint] = []
        last_close = base_price * (1 - 0.015)
        for idx in range(48):
            ts = start + timedelta(minutes=bucket_minutes * idx)
            shock = 1 + (rng.uniform(-0.007, 0.008) + math.sin(idx / 5.4) * 0.003)
            close = last_close * shock
            high = max(last_close, close) * (1 + rng.uniform(0.0008, 0.005))
            low = min(last_close, close) * (1 - rng.uniform(0.0008, 0.005))
            points.append(
                OhlcvPoint(
                    ts=ts,
                    open=round(last_close, 6),
                    high=round(high, 6),
                    low=round(low, 6),
                    close=round(close, 6),
                    volume=round(asset.market_cap * rng.uniform(0.0002, 0.0011), 2),
                )
            )
            last_close = close
        return points

    def get_orderbook(self, symbol: str) -> OrderbookSnapshot:
        balance = _pct(symbol, scale=0.28)
        return OrderbookSnapshot(
            symbol=symbol,
            bid_depth_1pct=round(18_000_000 * (1 + balance), 2),
            ask_depth_1pct=round(17_000_000 * (1 - balance / 2), 2),
            imbalance_1pct=round(balance, 4),
            spread_bps=round(0.72 + abs(_pct(symbol, scale=1.2)), 3),
        )


class MockCoinGlassAdapter(CoinGlassAdapter):
    def __init__(self, tickers: Dict[str, TickerSnapshot]) -> None:
        self._tickers = tickers

    def get_derivatives(self, symbol: str) -> DerivativesSnapshot:
        ticker = self._tickers[symbol]
        open_interest = ticker.volume_24h * (0.55 + abs(_pct(symbol, scale=0.22)))
        funding = _pct(symbol, scale=0.0009, bias=0.0002)
        oi_z = _pct(symbol, scale=1.8, bias=1.2)
        liq_proximity = max(0.0, min(100.0, 55 + (_wave(symbol, scale=22))))
        return DerivativesSnapshot(
            symbol=symbol,
            funding_rate=round(funding, 5),
            open_interest=round(open_interest, 2),
            open_interest_z=round(oi_z, 3),
            long_short_ratio=round(1.02 + _pct(symbol, scale=0.34), 3),
            long_liq_1h=round(abs(_wave(symbol, scale=14_000_000, bias=7_000_000)), 2),
            short_liq_1h=round(abs(_wave(symbol[::-1], scale=12_000_000, bias=6_500_000)), 2),
            crowding_percentile=round(max(0.0, min(100.0, 58 + (_wave(symbol, scale=26)))), 2),
            liquidation_proximity=round(liq_proximity, 2),
            taker_imbalance=round(_pct(symbol, scale=0.48), 4),
        )


class MockCoinGeckoAdapter(CoinGeckoAdapter):
    def __init__(self, tickers: Dict[str, TickerSnapshot]) -> None:
        self._tickers = tickers

    def get_market_caps(self) -> List[TickerSnapshot]:
        return list(self._tickers.values())

    def get_sector_metrics(self) -> List[SectorMetric]:
        return [
            SectorMetric("AI", 82, 74, 59, 63, 78),
            SectorMetric("L1", 77, 69, 65, 61, 71),
            SectorMetric("DeFi", 71, 66, 73, 76, 64),
            SectorMetric("Meme", 64, 83, 31, 25, 88),
            SectorMetric("RWA", 68, 61, 70, 67, 54),
            SectorMetric("DePIN", 74, 58, 55, 49, 62),
        ]


class MockDefiLlamaAdapter(DefiLlamaAdapter):
    def get_chain_metrics(self) -> List[ChainMetric]:
        return [
            ChainMetric("Ethereum", 80, 73, 76, 81, 77, 635_000_000, 6.1),
            ChainMetric("Solana", 84, 88, 91, 69, 74, 412_000_000, 11.2),
            ChainMetric("Base", 75, 81, 72, 66, 82, 289_000_000, 7.8),
            ChainMetric("Arbitrum", 68, 64, 70, 63, 61, 146_000_000, 3.9),
            ChainMetric("BNB Chain", 62, 58, 65, 57, 59, 98_000_000, 2.7),
        ]

    def get_protocol_leaders(self, metric: str, period: str) -> List[ProtocolMetric]:
        return [
            ProtocolMetric("Jupiter", "Solana", "DeFi", 18_200_000, 16.2),
            ProtocolMetric("Aave", "Ethereum", "DeFi", 14_700_000, 9.4),
            ProtocolMetric("Aerodrome", "Base", "DeFi", 9_800_000, 18.8),
            ProtocolMetric("Ethena", "Ethereum", "Stablecoin", 8_100_000, 11.3),
            ProtocolMetric("Ondo", "Ethereum", "RWA", 5_700_000, 13.5),
        ]


class MockDuneAdapter(DuneAdapter):
    def get_bridge_flows(self) -> List[BridgeFlow]:
        return [
            BridgeFlow("Ethereum", "Base", 124_000_000, 18.5),
            BridgeFlow("Ethereum", "Solana", 89_000_000, 9.8),
            BridgeFlow("Arbitrum", "Base", 41_000_000, 12.4),
            BridgeFlow("BNB Chain", "Solana", 27_000_000, -3.2),
        ]

    def get_narrative_heat(self) -> List[NarrativeHeat]:
        return [
            NarrativeHeat("AI", 84, 7.6),
            NarrativeHeat("DeFi", 79, 4.8),
            NarrativeHeat("L2", 66, 2.3),
            NarrativeHeat("Meme", 61, -5.1),
            NarrativeHeat("RWA", 74, 5.4),
        ]


class MockGlassnodeAdapter(GlassnodeAdapter):
    def get_flows(self, symbol: str) -> FlowSnapshot:
        exchange_flow = round((_wave(symbol, scale=220_000_000, bias=-45_000_000)), 2)
        stablecoin = round((_wave(symbol[::-1], scale=180_000_000, bias=75_000_000)), 2)
        bridge_inflow = round(abs(_wave(symbol + "x", scale=95_000_000, bias=40_000_000)), 2)
        accumulation = max(0.0, min(100.0, 53 + (_wave(symbol, scale=18))))
        whale_bias = "mixed"
        if exchange_flow < 0 and stablecoin > 0:
            whale_bias = "accumulating"
        elif exchange_flow > 0 and stablecoin < 0:
            whale_bias = "distributing"
        return FlowSnapshot(
            symbol=symbol,
            stablecoin_netflow=stablecoin,
            exchange_netflow=exchange_flow,
            bridge_inflow=bridge_inflow,
            whale_bias=whale_bias,
            onchain_accumulation=round(accumulation, 2),
        )

