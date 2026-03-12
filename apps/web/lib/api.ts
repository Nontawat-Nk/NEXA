import type { AlertEvent, AssetDetail, AssetOverview, MarketOverview } from "@crypto-intel/types";

import { buildMockAssetDetail, mockAlerts, mockOverview, mockRadar } from "@/lib/mocks";

const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
const allowMockFallback = process.env.NEXT_PUBLIC_ALLOW_MOCK_FALLBACK === "true";

export type CapitalFlowPayload = {
  chains: Array<{ name: string; score: number; stablecoinFlow: number; tvlDelta7d: number }>;
  sectors: Array<{ name: string; score: number; rsVsBtc: number; delta24h: number }>;
  bridge_flows: Array<{ from_chain: string; to_chain: string; amount_usd: number; delta_24h: number }>;
  protocol_leaders: Array<{ protocol: string; chain: string; sector: string; metric_value: number; metric_delta: number; score: number }>;
  narratives: Array<{ narrative: string; intensity: number; delta_24h: number }>;
};

export type RadarPayload = {
  scatter: Array<{ symbol: string; funding: number; openInterestZ: number; liquidationProximity: number; score: number }>;
  liquidationClusters: Array<{ symbol: string; longLiq1h: number; shortLiq1h: number; proximity: number; bias: string }>;
  opportunities: MarketOverview["opportunities"];
  risks: MarketOverview["risks"];
};

type RegimeWire = {
  ts: string;
  regime: MarketOverview["regime"]["regime"];
  confidence: number;
  btc_trend_score?: number;
  btcTrendScore?: number;
  alt_strength_score?: number;
  altStrengthScore?: number;
  leverage_heat_score?: number;
  leverageHeatScore?: number;
  stablecoin_liquidity_score?: number;
  stablecoinLiquidityScore?: number;
  onchain_participation_score?: number;
  onchainParticipationScore?: number;
  reasons?: string[];
};

type AssetWire = {
  symbol: string;
  name: string;
  price: number;
  change_24h?: number;
  change24h?: number;
  market_cap?: number;
  marketCap?: number;
  funding_rate?: number;
  fundingRate?: number;
  open_interest?: number;
  openInterest?: number;
  volume_24h?: number;
  volume24h?: number;
  composite_score?: number;
  compositeScore?: number;
  chain: string;
  sector: string;
};

type SectorWire = {
  name: string;
  score: number;
  rs_vs_btc?: number;
  rsVsBtc?: number;
  delta_24h?: number;
  delta24h?: number;
};

type ChainWire = {
  name: string;
  score: number;
  stablecoin_flow?: number;
  stablecoinFlow?: number;
  tvl_delta_7d?: number;
  tvlDelta7d?: number;
};

type ScatterWire = {
  symbol: string;
  funding: number;
  open_interest_z?: number;
  openInterestZ?: number;
  liquidation_proximity?: number;
  liquidationProximity?: number;
  score: number;
};

type LiquidationWire = {
  symbol: string;
  long_liq_1h?: number;
  longLiq1h?: number;
  short_liq_1h?: number;
  shortLiq1h?: number;
  proximity: number;
  bias: string;
};

type SignalWire = {
  symbol: string;
  timeframe: string;
  squeeze_risk_score?: number;
  squeezeRiskScore?: number;
  accumulation_score?: number;
  accumulationScore?: number;
  distribution_score?: number;
  distributionScore?: number;
  momentum_score?: number;
  momentumScore?: number;
  relative_strength_score?: number;
  relativeStrengthScore?: number;
  crowding_score?: number;
  crowdingScore?: number;
  onchain_score?: number;
  onchainScore?: number;
  composite_score?: number;
  compositeScore?: number;
  reasons?: string[];
};

type FlowWire = {
  stablecoin_netflow?: number;
  stablecoinNetflow?: number;
  exchange_netflow?: number;
  exchangeNetflow?: number;
  bridge_inflow?: number;
  bridgeInflow?: number;
  whale_bias?: AssetDetail["flows"]["whaleBias"];
  whaleBias?: AssetDetail["flows"]["whaleBias"];
};

type OrderbookWire = {
  bid_depth_1pct?: number;
  bidDepth1pct?: number;
  ask_depth_1pct?: number;
  askDepth1pct?: number;
  imbalance_1pct?: number;
  imbalance1pct?: number;
  spread_bps?: number;
  spreadBps?: number;
};

type AssetDetailWire = {
  overview: AssetWire;
  ohlcv: AssetDetail["ohlcv"];
  derivatives: {
    open_interest?: number;
    openInterest?: number;
    funding_rate?: number;
    fundingRate?: number;
    long_short_ratio?: number;
    longShortRatio?: number;
    short_liquidations_1h?: number;
    shortLiquidations1h?: number;
    long_liquidations_1h?: number;
    longLiquidations1h?: number;
  };
  flows: FlowWire;
  signal: SignalWire;
  orderbook: OrderbookWire;
};

type MarketOverviewWire = {
  regime: RegimeWire;
  assets: AssetWire[];
  opportunities: MarketOverview["opportunities"];
  risks: MarketOverview["risks"];
  sectors: SectorWire[];
  chains: ChainWire[];
};

type CapitalFlowWire = {
  chains: ChainWire[];
  sectors: SectorWire[];
  bridge_flows: CapitalFlowPayload["bridge_flows"];
  protocol_leaders: CapitalFlowPayload["protocol_leaders"];
  narratives: CapitalFlowPayload["narratives"];
};

type RadarWire = {
  scatter: ScatterWire[];
  liquidation_clusters: LiquidationWire[];
  opportunities: RadarPayload["opportunities"];
  risks: RadarPayload["risks"];
};

type AlertWire = {
  id: number;
  severity: AlertEvent["severity"];
  title: string;
  body: string;
  fired_at?: string;
  firedAt?: string;
};

async function fetchJson<T>(path: string, fallback: T): Promise<T> {
  try {
    const response = await fetch(`${apiBaseUrl}${path}`, {
      cache: "no-store",
    });
    if (!response.ok) {
      throw new Error(`Request failed: ${response.status}`);
    }
    return (await response.json()) as T;
  } catch (error) {
    if (allowMockFallback) {
      console.warn(`[NEXA WEB] Falling back to mock data for ${path}.`, error);
      return fallback;
    }

    const message = error instanceof Error ? error.message : "Unknown fetch error";
    throw new Error(
      `Live API request failed for ${path}. Start the API service or set NEXT_PUBLIC_ALLOW_MOCK_FALLBACK=true to use mock data. ${message}`,
    );
  }
}

export function isMockFallbackEnabled(): boolean {
  return allowMockFallback;
}

export function getApiBaseUrl(): string {
  return apiBaseUrl;
}

export function getDataModeLabel(): string {
  return allowMockFallback ? "live-with-mock-fallback" : "live-only";
}

function normalizeTimestamp(value: string): string {
  return new Date(value).toISOString();
}

function mapRegime(data: RegimeWire): MarketOverview["regime"] {
  return {
    ts: normalizeTimestamp(data.ts),
    regime: data.regime,
    confidence: data.confidence ?? 0,
    btcTrendScore: data.btc_trend_score ?? data.btcTrendScore ?? 0,
    altStrengthScore: data.alt_strength_score ?? data.altStrengthScore ?? 0,
    leverageHeatScore: data.leverage_heat_score ?? data.leverageHeatScore ?? 0,
    stablecoinLiquidityScore: data.stablecoin_liquidity_score ?? data.stablecoinLiquidityScore ?? 0,
    onchainParticipationScore: data.onchain_participation_score ?? data.onchainParticipationScore ?? 0,
    reasons: data.reasons ?? [],
  };
}

function mapAsset(data: AssetWire): AssetOverview {
  return {
    symbol: data.symbol,
    name: data.name,
    price: data.price ?? 0,
    change24h: data.change_24h ?? data.change24h ?? 0,
    marketCap: data.market_cap ?? data.marketCap ?? 0,
    fundingRate: data.funding_rate ?? data.fundingRate ?? 0,
    openInterest: data.open_interest ?? data.openInterest ?? 0,
    volume24h: data.volume_24h ?? data.volume24h ?? 0,
    compositeScore: data.composite_score ?? data.compositeScore ?? 0,
    chain: data.chain,
    sector: data.sector,
  };
}

function mapOhlcvPoints(points: AssetDetail["ohlcv"]): AssetDetail["ohlcv"] {
  return points.map((point) => ({
    ...point,
    ts: normalizeTimestamp(point.ts),
  }));
}

function mapAssetDetailWire(wire: AssetDetailWire): AssetDetail {
  return {
    overview: mapAsset(wire.overview),
    ohlcv: mapOhlcvPoints(wire.ohlcv),
    derivatives: {
      openInterest: wire.derivatives.open_interest ?? wire.derivatives.openInterest ?? 0,
      fundingRate: wire.derivatives.funding_rate ?? wire.derivatives.fundingRate ?? 0,
      longShortRatio: wire.derivatives.long_short_ratio ?? wire.derivatives.longShortRatio ?? 0,
      shortLiquidations1h: wire.derivatives.short_liquidations_1h ?? wire.derivatives.shortLiquidations1h ?? 0,
      longLiquidations1h: wire.derivatives.long_liquidations_1h ?? wire.derivatives.longLiquidations1h ?? 0,
    },
    flows: {
      stablecoinNetflow: wire.flows.stablecoin_netflow ?? wire.flows.stablecoinNetflow ?? 0,
      exchangeNetflow: wire.flows.exchange_netflow ?? wire.flows.exchangeNetflow ?? 0,
      bridgeInflow: wire.flows.bridge_inflow ?? wire.flows.bridgeInflow ?? 0,
      whaleBias: wire.flows.whale_bias ?? wire.flows.whaleBias ?? "mixed",
    },
    signal: {
      symbol: wire.signal.symbol,
      timeframe: wire.signal.timeframe,
      squeezeRiskScore: wire.signal.squeeze_risk_score ?? wire.signal.squeezeRiskScore ?? 0,
      accumulationScore: wire.signal.accumulation_score ?? wire.signal.accumulationScore ?? 0,
      distributionScore: wire.signal.distribution_score ?? wire.signal.distributionScore ?? 0,
      momentumScore: wire.signal.momentum_score ?? wire.signal.momentumScore ?? 0,
      relativeStrengthScore: wire.signal.relative_strength_score ?? wire.signal.relativeStrengthScore ?? 0,
      crowdingScore: wire.signal.crowding_score ?? wire.signal.crowdingScore ?? 0,
      onchainScore: wire.signal.onchain_score ?? wire.signal.onchainScore ?? 0,
      compositeScore: wire.signal.composite_score ?? wire.signal.compositeScore ?? 0,
      reasons: wire.signal.reasons ?? [],
    },
    orderbook: {
      bidDepth1pct: wire.orderbook.bid_depth_1pct ?? wire.orderbook.bidDepth1pct ?? 0,
      askDepth1pct: wire.orderbook.ask_depth_1pct ?? wire.orderbook.askDepth1pct ?? 0,
      imbalance1pct: wire.orderbook.imbalance_1pct ?? wire.orderbook.imbalance1pct ?? 0,
      spreadBps: wire.orderbook.spread_bps ?? wire.orderbook.spreadBps ?? 0,
    },
  };
}

export async function getMarketOverview(): Promise<MarketOverview> {
  const data = await fetchJson<MarketOverviewWire | MarketOverview>("/api/v1/market/overview", mockOverview);
  if ("assets" in data && Array.isArray(data.assets) && "change_24h" in (data.assets[0] ?? {})) {
    return {
      regime: mapRegime(data.regime),
      assets: data.assets.map(mapAsset),
      opportunities: data.opportunities,
      risks: data.risks,
      sectors: data.sectors.map((item: SectorWire) => ({
        name: item.name,
        score: item.score,
        rsVsBtc: item.rs_vs_btc ?? item.rsVsBtc ?? 0,
        delta24h: item.delta_24h ?? item.delta24h ?? 0,
      })),
      chains: data.chains.map((item: ChainWire) => ({
        name: item.name,
        score: item.score,
        stablecoinFlow: item.stablecoin_flow ?? item.stablecoinFlow ?? 0,
        tvlDelta7d: item.tvl_delta_7d ?? item.tvlDelta7d ?? 0,
      })),
    };
  }
  return data as MarketOverview;
}

export async function getCapitalFlow(): Promise<CapitalFlowPayload> {
  const fallback = {
    chains: mockOverview.chains,
    sectors: mockOverview.sectors,
    bridge_flows: [
      { from_chain: "Ethereum", to_chain: "Base", amount_usd: 124_000_000, delta_24h: 18.5 },
      { from_chain: "Ethereum", to_chain: "Solana", amount_usd: 89_000_000, delta_24h: 9.8 },
      { from_chain: "Arbitrum", to_chain: "Base", amount_usd: 41_000_000, delta_24h: 12.4 },
    ],
    protocol_leaders: [
      { protocol: "Jupiter", chain: "Solana", sector: "DeFi", metric_value: 18_200_000, metric_delta: 16.2, score: 86 },
      { protocol: "Aave", chain: "Ethereum", sector: "DeFi", metric_value: 14_700_000, metric_delta: 9.4, score: 79 },
      { protocol: "Ondo", chain: "Ethereum", sector: "RWA", metric_value: 5_700_000, metric_delta: 13.5, score: 81 },
    ],
    narratives: [
      { narrative: "AI", intensity: 84, delta_24h: 7.6 },
      { narrative: "DeFi", intensity: 79, delta_24h: 4.8 },
      { narrative: "RWA", intensity: 74, delta_24h: 5.4 },
      { narrative: "Meme", intensity: 61, delta_24h: -5.1 },
    ],
  };
  const data = await fetchJson<CapitalFlowWire | CapitalFlowPayload>("/api/v1/market/capital-flow", fallback);
  if ("bridge_flows" in data) {
    return {
      chains: data.chains.map((item: ChainWire) => ({
        name: item.name,
        score: item.score,
        stablecoinFlow: item.stablecoin_flow ?? item.stablecoinFlow ?? 0,
        tvlDelta7d: item.tvl_delta_7d ?? item.tvlDelta7d ?? 0,
      })),
      sectors: data.sectors.map((item: SectorWire) => ({
        name: item.name,
        score: item.score,
        rsVsBtc: item.rs_vs_btc ?? item.rsVsBtc ?? 0,
        delta24h: item.delta_24h ?? item.delta24h ?? 0,
      })),
      bridge_flows: data.bridge_flows,
      protocol_leaders: data.protocol_leaders,
      narratives: data.narratives,
    };
  }
  return data as CapitalFlowPayload;
}

export async function getRadar(): Promise<RadarPayload> {
  const fallback = {
    scatter: mockRadar.scatter,
    liquidation_clusters: mockRadar.liquidationClusters,
    opportunities: mockRadar.opportunities,
    risks: mockRadar.risks,
  };
  const data = await fetchJson<RadarWire | typeof fallback>("/api/v1/market/radar", fallback);
  return {
    scatter: data.scatter.map((item: ScatterWire) => ({
      symbol: item.symbol,
      funding: item.funding,
      openInterestZ: item.open_interest_z ?? item.openInterestZ ?? 0,
      liquidationProximity: item.liquidation_proximity ?? item.liquidationProximity ?? 0,
      score: item.score,
    })),
    liquidationClusters: data.liquidation_clusters.map((item: LiquidationWire) => ({
      symbol: item.symbol,
      longLiq1h: item.long_liq_1h ?? item.longLiq1h ?? 0,
      shortLiq1h: item.short_liq_1h ?? item.shortLiq1h ?? 0,
      proximity: item.proximity,
      bias: item.bias,
    })),
    opportunities: data.opportunities,
    risks: data.risks,
  };
}

export async function getAssets(): Promise<AssetOverview[]> {
  const data = await fetchJson<AssetWire[] | AssetOverview[]>("/api/v1/assets", mockOverview.assets);
  return data.map(mapAsset);
}

export async function getAssetDetail(symbol: string): Promise<AssetDetail> {
  const fallback = buildMockAssetDetail(symbol.toUpperCase());
  const data = await fetchJson<AssetDetailWire | AssetDetail>(`/api/v1/assets/${symbol}`, fallback);
  if ("overview" in data && "change_24h" in data.overview) {
    return mapAssetDetailWire(data as AssetDetailWire);
  }
  return {
    ...(data as AssetDetail),
    ohlcv: mapOhlcvPoints((data as AssetDetail).ohlcv),
  };
}

export async function getAlerts(): Promise<AlertEvent[]> {
  const data = await fetchJson<AlertWire[] | AlertEvent[]>("/api/v1/alerts/feed", mockAlerts);
  return data.map((item: AlertWire) => ({
    id: item.id,
    severity: item.severity,
    title: item.title,
    body: item.body,
    firedAt: item.fired_at ?? item.firedAt ?? new Date().toISOString(),
  }));
}

export function getMarketWsUrl(path: string): string {
  const httpUrl = apiBaseUrl.replace(/^http/, "ws");
  return `${httpUrl}${path}`;
}
