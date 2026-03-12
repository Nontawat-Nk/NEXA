from __future__ import annotations

import json
import math
import threading
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from statistics import fmean, pstdev
from typing import Dict, Iterable, List, Mapping, MutableMapping

from app.services.adapters.interfaces import AssetDescriptor


BINANCE_FAPI_BASE = "https://fapi.binance.com"
COINGECKO_API_BASE = "https://api.coingecko.com/api/v3"
DEFILLAMA_API_BASE = "https://api.llama.fi"
DEFILLAMA_STABLECOINS_BASE = "https://stablecoins.llama.fi"


@dataclass(frozen=True)
class AssetMeta:
    symbol: str
    pair: str
    name: str
    chain: str
    sector: str
    coingecko_id: str
    price_multiplier: float = 1.0


LIVE_ASSETS: tuple[AssetMeta, ...] = (
    AssetMeta("BTC", "BTCUSDT", "Bitcoin", "Bitcoin", "Store of Value", "bitcoin"),
    AssetMeta("ETH", "ETHUSDT", "Ethereum", "Ethereum", "L1", "ethereum"),
    AssetMeta("SOL", "SOLUSDT", "Solana", "Solana", "L1", "solana"),
    AssetMeta("NEAR", "NEARUSDT", "NEAR Protocol", "NEAR", "L1", "near"),
    AssetMeta("BCH", "BCHUSDT", "Bitcoin Cash", "Bitcoin Cash", "Store of Value", "bitcoin-cash"),
)


TRACKED_CHAINS: tuple[str, ...] = ("Ethereum", "Solana", "Base", "Arbitrum", "Binance")
DISPLAY_CHAIN_NAMES: Dict[str, str] = {
    "Binance": "BNB Chain",
}
SECTOR_CATEGORY_IDS: Dict[str, str] = {
    "AI": "artificial-intelligence",
    "L1": "smart-contract-platform",
    "DeFi": "decentralized-finance-defi",
    "Meme": "meme-token",
    "RWA": "real-world-assets-rwa",
}
PROTOCOL_SECTOR_MAP: Dict[str, str] = {
    "Bridge": "DeFi",
    "CDP": "DeFi",
    "Cross Chain": "DeFi",
    "Derivatives": "DeFi",
    "Dexes": "DeFi",
    "Lending": "DeFi",
    "Options": "DeFi",
    "Prediction Market": "DeFi",
    "Yield": "DeFi",
    "Yield Aggregator": "DeFi",
    "RWA": "RWA",
}


def clamp(value: float, lower: float = 0.0, upper: float = 100.0) -> float:
    return max(lower, min(upper, value))


def percentile_rank(value: float, population: Iterable[float]) -> float:
    values = list(population)
    if not values:
        return 50.0
    less_or_equal = sum(1 for item in values if item <= value)
    return clamp((less_or_equal / float(len(values))) * 100.0)


def latest_zscore(values: Iterable[float]) -> float:
    series = list(values)
    if len(series) < 2:
        return 0.0
    mean = fmean(series)
    sigma = pstdev(series)
    if sigma == 0:
        return 0.0
    return (series[-1] - mean) / sigma


def min_max_scale(values: Mapping[str, float]) -> Dict[str, float]:
    if not values:
        return {}
    low = min(values.values())
    high = max(values.values())
    if math.isclose(low, high):
        return {key: 50.0 for key in values}
    return {key: clamp(((value - low) / (high - low)) * 100.0) for key, value in values.items()}


def percent_change(current: float, previous: float) -> float:
    if previous == 0:
        return 0.0
    return ((current - previous) / previous) * 100.0


def display_chain_name(name: str) -> str:
    return DISPLAY_CHAIN_NAMES.get(name, name)


def build_asset_descriptor(meta: AssetMeta, market_row: Mapping[str, object], last_price: float) -> AssetDescriptor:
    return AssetDescriptor(
        symbol=meta.symbol,
        name=meta.name,
        chain=meta.chain,
        sector=meta.sector,
        base_price=last_price,
        market_cap=float(market_row.get("market_cap") or 0.0),
    )


class JsonTtlCache:
    def __init__(self) -> None:
        self._entries: MutableMapping[str, tuple[float, object]] = {}
        self._lock = threading.RLock()

    def get_or_load(self, key: str, ttl_seconds: float, loader):
        now = time.time()
        with self._lock:
            cached = self._entries.get(key)
            if cached and cached[0] > now:
                return cached[1]
        value = loader()
        with self._lock:
            self._entries[key] = (now + ttl_seconds, value)
        return value


class LiveDataContext:
    def __init__(self) -> None:
        self._cache = JsonTtlCache()
        self._assets = {item.symbol: item for item in LIVE_ASSETS}

    def asset_meta(self, symbol: str) -> AssetMeta:
        try:
            return self._assets[symbol.upper()]
        except KeyError as exc:
            raise KeyError(f"Unsupported live asset {symbol}") from exc

    def asset_metas(self) -> List[AssetMeta]:
        return list(LIVE_ASSETS)

    def _fetch_json(self, key: str, url: str, ttl_seconds: float):
        def loader():
            request = urllib.request.Request(url, headers={"User-Agent": "NEXA/0.1"})
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.loads(response.read().decode("utf-8"))

        return self._cache.get_or_load(key, ttl_seconds, loader)

    def _binance_get(self, path: str, params: Mapping[str, object], ttl_seconds: float):
        query = urllib.parse.urlencode(params)
        url = f"{BINANCE_FAPI_BASE}{path}?{query}"
        return self._fetch_json(f"binance:{path}:{query}", url, ttl_seconds)

    def _coingecko_get(self, path: str, params: Mapping[str, object], ttl_seconds: float):
        query = urllib.parse.urlencode(params)
        url = f"{COINGECKO_API_BASE}{path}?{query}"
        return self._fetch_json(f"coingecko:{path}:{query}", url, ttl_seconds)

    def _defillama_get(self, base_url: str, path: str, params: Mapping[str, object], ttl_seconds: float):
        query = urllib.parse.urlencode(params)
        suffix = f"?{query}" if query else ""
        url = f"{base_url}{path}{suffix}"
        return self._fetch_json(f"defillama:{base_url}:{path}:{query}", url, ttl_seconds)

    def get_coin_markets(self) -> List[dict]:
        ids = ",".join(meta.coingecko_id for meta in LIVE_ASSETS)
        return self._coingecko_get(
            "/coins/markets",
            {
                "vs_currency": "usd",
                "ids": ids,
                "price_change_percentage": "24h",
            },
            ttl_seconds=30.0,
        )

    def get_coin_market_map(self) -> Dict[str, dict]:
        return {row["id"]: row for row in self.get_coin_markets()}

    def get_categories(self) -> List[dict]:
        return self._coingecko_get("/coins/categories", {}, ttl_seconds=300.0)

    def get_category_map(self) -> Dict[str, dict]:
        return {row["id"]: row for row in self.get_categories()}

    def get_llama_chains(self) -> List[dict]:
        return self._defillama_get(DEFILLAMA_API_BASE, "/v2/chains", {}, ttl_seconds=300.0)

    def get_llama_protocols(self) -> List[dict]:
        return self._defillama_get(DEFILLAMA_API_BASE, "/protocols", {}, ttl_seconds=300.0)

    def get_llama_stablecoins(self) -> dict:
        return self._defillama_get(
            DEFILLAMA_STABLECOINS_BASE,
            "/stablecoins",
            {"includePrices": "true"},
            ttl_seconds=300.0,
        )

    def get_binance_ticker(self, pair: str) -> dict:
        return self._binance_get("/fapi/v1/ticker/24hr", {"symbol": pair}, ttl_seconds=5.0)

    def get_binance_klines(self, pair: str, interval: str, limit: int) -> List[list]:
        return self._binance_get(
            "/fapi/v1/klines",
            {"symbol": pair, "interval": interval, "limit": limit},
            ttl_seconds=15.0,
        )

    def get_binance_depth(self, pair: str, limit: int = 50) -> dict:
        return self._binance_get("/fapi/v1/depth", {"symbol": pair, "limit": limit}, ttl_seconds=5.0)

    def get_open_interest_history(self, pair: str, limit: int = 30) -> List[dict]:
        return self._binance_get(
            "/futures/data/openInterestHist",
            {"symbol": pair, "period": "5m", "limit": limit},
            ttl_seconds=20.0,
        )

    def get_funding_history(self, pair: str, limit: int = 21) -> List[dict]:
        return self._binance_get("/fapi/v1/fundingRate", {"symbol": pair, "limit": limit}, ttl_seconds=120.0)

    def get_long_short_history(self, pair: str, limit: int = 30) -> List[dict]:
        return self._binance_get(
            "/futures/data/globalLongShortAccountRatio",
            {"symbol": pair, "period": "5m", "limit": limit},
            ttl_seconds=20.0,
        )

    def get_taker_ratio_history(self, pair: str, limit: int = 30) -> List[dict]:
        return self._binance_get(
            "/futures/data/takerlongshortRatio",
            {"symbol": pair, "period": "5m", "limit": limit},
            ttl_seconds=20.0,
        )

    def get_stablecoin_chain_totals(self) -> Dict[str, Dict[str, float]]:
        data = self.get_llama_stablecoins()
        totals: Dict[str, Dict[str, float]] = {}
        for asset in data.get("peggedAssets", []):
            for chain_name, payload in asset.get("chainCirculating", {}).items():
                current = float(payload.get("current", {}).get("peggedUSD") or 0.0)
                prev_day = float(payload.get("circulatingPrevDay", {}).get("peggedUSD") or 0.0)
                prev_week = float(payload.get("circulatingPrevWeek", {}).get("peggedUSD") or 0.0)
                bucket = totals.setdefault(chain_name, {"current": 0.0, "prev_day": 0.0, "prev_week": 0.0})
                bucket["current"] += current
                bucket["prev_day"] += prev_day
                bucket["prev_week"] += prev_week
        return totals

    def get_protocol_chain_aggregates(self) -> Dict[str, Dict[str, float]]:
        totals = {chain: {"tvl": 0.0, "change_1d": 0.0, "change_7d": 0.0, "weight": 0.0} for chain in TRACKED_CHAINS}
        for row in self.get_llama_protocols():
            category = str(row.get("category") or "")
            if category == "CEX":
                continue
            chains = [chain for chain in row.get("chains", []) if chain in TRACKED_CHAINS]
            if not chains:
                continue
            tvl = float(row.get("tvl") or 0.0)
            if tvl <= 0:
                continue
            share = tvl / float(len(chains))
            change_1d = float(row.get("change_1d") or 0.0)
            change_7d = float(row.get("change_7d") or 0.0)
            for chain in chains:
                bucket = totals[chain]
                bucket["tvl"] += share
                bucket["change_1d"] += change_1d * share
                bucket["change_7d"] += change_7d * share
                bucket["weight"] += share
        for chain, bucket in totals.items():
            weight = bucket.pop("weight")
            if weight > 0:
                bucket["change_1d"] /= weight
                bucket["change_7d"] /= weight
        return totals

    def get_protocol_sector_aggregates(self) -> Dict[str, Dict[str, float]]:
        totals = {sector: {"tvl": 0.0, "change_1d": 0.0, "change_7d": 0.0, "weight": 0.0} for sector in SECTOR_CATEGORY_IDS}
        for row in self.get_llama_protocols():
            sector = PROTOCOL_SECTOR_MAP.get(str(row.get("category") or ""))
            if not sector:
                continue
            tvl = float(row.get("tvl") or 0.0)
            if tvl <= 0:
                continue
            change_1d = float(row.get("change_1d") or 0.0)
            change_7d = float(row.get("change_7d") or 0.0)
            bucket = totals[sector]
            bucket["tvl"] += tvl
            bucket["change_1d"] += change_1d * tvl
            bucket["change_7d"] += change_7d * tvl
            bucket["weight"] += tvl
        for sector, bucket in totals.items():
            weight = bucket.pop("weight")
            if weight > 0:
                bucket["change_1d"] /= weight
                bucket["change_7d"] /= weight
        return totals

    def get_sector_open_interest_ratio(self) -> Dict[str, float]:
        market_map = self.get_coin_market_map()
        ratios = {sector: 0.0 for sector in SECTOR_CATEGORY_IDS}
        for meta in LIVE_ASSETS:
            if meta.sector not in ratios:
                continue
            oi_history = self.get_open_interest_history(meta.pair, limit=2)
            if not oi_history:
                continue
            oi_usd = float(oi_history[-1].get("sumOpenInterestValue") or 0.0)
            market_cap = float(market_map.get(meta.coingecko_id, {}).get("market_cap") or 0.0)
            if market_cap <= 0:
                continue
            ratios[meta.sector] += oi_usd / market_cap
        return ratios
