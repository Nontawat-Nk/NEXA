import type {
  AlertEvent,
  AssetDetail,
  AssetOverview,
  AssetSignalSnapshot,
  ChainHeatmapCell,
  FlowSnapshot,
  LiquidationCluster,
  MarketOverview,
  MarketRegimeSnapshot,
  OpportunityRow,
  OhlcvPoint,
  RiskRow,
  ScatterPoint,
  SectorHeatmapCell,
} from "@crypto-intel/types";

const regime: MarketRegimeSnapshot = {
  ts: new Date().toISOString(),
  regime: "risk_on",
  confidence: 71.8,
  btcTrendScore: 72.3,
  altStrengthScore: 69.4,
  leverageHeatScore: 61.2,
  stablecoinLiquidityScore: 74.1,
  onchainParticipationScore: 68.9,
  reasons: [
    "BTC structure remains constructive above trend support.",
    "Stablecoin liquidity is expanding faster than leverage heat.",
    "Alt breadth is broadening into AI, L1, and RWA.",
  ],
};

const assets: AssetOverview[] = [
  {
    symbol: "BTC",
    name: "Bitcoin",
    price: 82412,
    change24h: 2.14,
    marketCap: 1_610_000_000_000,
    fundingRate: 0.009,
    openInterest: 21_400_000_000,
    volume24h: 44_200_000_000,
    compositeScore: 67.2,
    chain: "Bitcoin",
    sector: "Store of Value",
  },
  {
    symbol: "ETH",
    name: "Ethereum",
    price: 4238,
    change24h: 3.41,
    marketCap: 520_000_000_000,
    fundingRate: 0.012,
    openInterest: 12_100_000_000,
    volume24h: 19_200_000_000,
    compositeScore: 71.3,
    chain: "Ethereum",
    sector: "L1",
  },
  {
    symbol: "SOL",
    name: "Solana",
    price: 216.4,
    change24h: 5.92,
    marketCap: 97_000_000_000,
    fundingRate: 0.026,
    openInterest: 3_800_000_000,
    volume24h: 8_400_000_000,
    compositeScore: 79.8,
    chain: "Solana",
    sector: "L1",
  },
  {
    symbol: "ONDO",
    name: "Ondo Finance",
    price: 1.56,
    change24h: 4.76,
    marketCap: 2_100_000_000,
    fundingRate: 0.011,
    openInterest: 114_000_000,
    volume24h: 212_000_000,
    compositeScore: 76.4,
    chain: "Ethereum",
    sector: "RWA",
  },
];

const opportunities: OpportunityRow[] = [
  {
    symbol: "SOL",
    setup: "Spot-led breakout",
    score: 84.2,
    risk: "moderate",
    drivers: ["Spot demand leading perp chase", "Stablecoin bridge inflow rising"],
  },
  {
    symbol: "ONDO",
    setup: "RWA rotation",
    score: 79.1,
    risk: "low",
    drivers: ["Sector relative strength vs BTC", "Positive exchange outflow"],
  },
  {
    symbol: "ETH",
    setup: "Accumulation continuation",
    score: 74.6,
    risk: "low",
    drivers: ["Stablecoin liquidity supportive", "Funding still contained"],
  },
];

const risks: RiskRow[] = [
  {
    symbol: "PEPE",
    setup: "Crowded long unwind",
    score: 88.8,
    hazard: "Funding + OI both stretched",
    drivers: ["Perp-led move", "Weak on-chain support"],
  },
  {
    symbol: "BTC",
    setup: "Local fake breakout",
    score: 66.2,
    hazard: "Longs building into resistance",
    drivers: ["Crowding percentile elevated", "Whale inflow to exchanges"],
  },
];

const sectors: SectorHeatmapCell[] = [
  { name: "AI", score: 78.4, rsVsBtc: 12.4, delta24h: 9.2 },
  { name: "L1", score: 74.1, rsVsBtc: 8.3, delta24h: 6.1 },
  { name: "DeFi", score: 71.5, rsVsBtc: 6.7, delta24h: 4.3 },
  { name: "RWA", score: 68.9, rsVsBtc: 9.4, delta24h: 5.1 },
  { name: "Meme", score: 55.7, rsVsBtc: -2.4, delta24h: -6.8 },
];

const chains: ChainHeatmapCell[] = [
  { name: "Solana", score: 83.8, stablecoinFlow: 412_000_000, tvlDelta7d: 11.2 },
  { name: "Ethereum", score: 77.4, stablecoinFlow: 635_000_000, tvlDelta7d: 6.1 },
  { name: "Base", score: 75.2, stablecoinFlow: 289_000_000, tvlDelta7d: 7.8 },
  { name: "Arbitrum", score: 66.8, stablecoinFlow: 146_000_000, tvlDelta7d: 3.9 },
];

export const mockOverview: MarketOverview = {
  regime,
  assets,
  opportunities,
  risks,
  sectors,
  chains,
};

export const mockRadar: {
  scatter: ScatterPoint[];
  liquidationClusters: LiquidationCluster[];
  opportunities: OpportunityRow[];
  risks: RiskRow[];
} = {
  scatter: [
    { symbol: "BTC", funding: 0.009, openInterestZ: 1.8, liquidationProximity: 72, score: 66.2 },
    { symbol: "ETH", funding: 0.012, openInterestZ: 1.4, liquidationProximity: 58, score: 61.1 },
    { symbol: "SOL", funding: 0.026, openInterestZ: 2.6, liquidationProximity: 84, score: 82.7 },
    { symbol: "ONDO", funding: 0.011, openInterestZ: 1.2, liquidationProximity: 54, score: 57.9 },
    { symbol: "PEPE", funding: 0.041, openInterestZ: 3.4, liquidationProximity: 88, score: 91.6 },
  ],
  liquidationClusters: [
    { symbol: "PEPE", longLiq1h: 21_400_000, shortLiq1h: 9_200_000, proximity: 88, bias: "long-flush" },
    { symbol: "SOL", longLiq1h: 12_800_000, shortLiq1h: 19_100_000, proximity: 84, bias: "short-squeeze" },
    { symbol: "BTC", longLiq1h: 18_200_000, shortLiq1h: 14_500_000, proximity: 72, bias: "long-flush" },
  ],
  opportunities,
  risks,
};

export const mockAlerts: AlertEvent[] = [
  {
    id: 1,
    severity: "warning",
    title: "SOL leverage heating up",
    body: "Funding and OI expanded together while spot demand stayed positive.",
    firedAt: new Date().toISOString(),
  },
  {
    id: 2,
    severity: "info",
    title: "Base bridge inflow accelerating",
    body: "Stablecoin and bridge flows are reinforcing Base ecosystem rotation.",
    firedAt: new Date().toISOString(),
  },
];

export function buildMockOhlcv(symbol: string): OhlcvPoint[] {
  const base = assets.find((asset) => asset.symbol === symbol)?.price ?? 120;
  return Array.from({ length: 48 }, (_, index) => {
    const ts = new Date(Date.now() - (47 - index) * 60 * 60 * 1000).toISOString();
    const open = base * (1 + Math.sin(index / 4) * 0.02);
    const close = open * (1 + Math.cos(index / 5) * 0.01);
    return {
      ts,
      open,
      high: Math.max(open, close) * 1.01,
      low: Math.min(open, close) * 0.99,
      close,
      volume: 10_000_000 + index * 250_000,
    };
  });
}

export function buildMockSignal(symbol: string): AssetSignalSnapshot {
  const asset = assets.find((item) => item.symbol === symbol) ?? assets[0];
  const boost = asset.compositeScore - 50;
  return {
    symbol,
    timeframe: "1h",
    squeezeRiskScore: Math.min(95, 45 + boost * 0.9),
    accumulationScore: Math.min(92, 52 + boost * 1.1),
    distributionScore: Math.max(28, 70 - boost * 0.6),
    momentumScore: Math.min(95, 50 + boost),
    relativeStrengthScore: Math.min(96, 56 + boost),
    crowdingScore: Math.min(93, 40 + boost * 0.8),
    onchainScore: Math.min(90, 51 + boost * 0.85),
    compositeScore: asset.compositeScore,
    reasons: [
      `${symbol} stablecoin liquidity remains constructive.`,
      `${symbol} crowding is manageable relative to current trend strength.`,
      `On-chain participation and bridge flow are supporting continuation.`,
    ],
  };
}

export function buildMockFlow(symbol: string): FlowSnapshot {
  const asset = assets.find((item) => item.symbol === symbol) ?? assets[0];
  return {
    stablecoinNetflow: asset.symbol === "SOL" ? 182_000_000 : 94_000_000,
    exchangeNetflow: asset.symbol === "BTC" ? 38_000_000 : -54_000_000,
    bridgeInflow: asset.symbol === "ONDO" ? 71_000_000 : 48_000_000,
    whaleBias: asset.compositeScore >= 70 ? "accumulating" : "mixed",
  };
}

export function buildMockAssetDetail(symbol: string): AssetDetail {
  const overview = assets.find((asset) => asset.symbol === symbol) ?? assets[0];
  return {
    overview,
    ohlcv: buildMockOhlcv(overview.symbol),
    derivatives: {
      openInterest: overview.openInterest,
      fundingRate: overview.fundingRate,
      longShortRatio: overview.symbol === "SOL" ? 1.18 : 1.04,
      shortLiquidations1h: overview.symbol === "SOL" ? 19_100_000 : 8_400_000,
      longLiquidations1h: overview.symbol === "BTC" ? 18_200_000 : 10_100_000,
    },
    flows: buildMockFlow(overview.symbol),
    signal: buildMockSignal(overview.symbol),
    orderbook: {
      bidDepth1pct: 18_200_000,
      askDepth1pct: 16_800_000,
      imbalance1pct: 0.16,
      spreadBps: 1.2,
    },
  };
}

