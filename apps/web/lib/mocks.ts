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
    price: 70_812,
    change24h: -0.52,
    marketCap: 1_410_000_000_000,
    fundingRate: -0.00006,
    openInterest: 5_820_000_000,
    volume24h: 14_700_000_000,
    compositeScore: 49.5,
    chain: "Bitcoin",
    sector: "Store of Value",
  },
  {
    symbol: "ETH",
    name: "Ethereum",
    price: 2_072.5,
    change24h: -0.26,
    marketCap: 249_000_000_000,
    fundingRate: 0.00003,
    openInterest: 4_350_000_000,
    volume24h: 10_490_000_000,
    compositeScore: 56.4,
    chain: "Ethereum",
    sector: "L1",
  },
  {
    symbol: "SOL",
    name: "Solana",
    price: 86.83,
    change24h: -1.71,
    marketCap: 49_400_000_000,
    fundingRate: -0.0001,
    openInterest: 803_000_000,
    volume24h: 2_286_000_000,
    compositeScore: 51.5,
    chain: "Solana",
    sector: "L1",
  },
  {
    symbol: "NEAR",
    name: "NEAR Protocol",
    price: 3.12,
    change24h: 1.24,
    marketCap: 3_500_000_000,
    fundingRate: 0.00008,
    openInterest: 96_000_000,
    volume24h: 174_000_000,
    compositeScore: 58.2,
    chain: "NEAR",
    sector: "L1",
  },
  {
    symbol: "BCH",
    name: "Bitcoin Cash",
    price: 328.4,
    change24h: -0.93,
    marketCap: 6_500_000_000,
    fundingRate: 0.00001,
    openInterest: 182_000_000,
    volume24h: 286_000_000,
    compositeScore: 54.1,
    chain: "Bitcoin Cash",
    sector: "Store of Value",
  },
];

const opportunities: OpportunityRow[] = [
  {
    symbol: "NEAR",
    setup: "Accumulation continuation",
    score: 72.4,
    risk: "moderate",
    drivers: ["Low crowding versus peer L1s", "Exchange outflow remains constructive"],
  },
  {
    symbol: "ETH",
    setup: "Relative strength rebound",
    score: 68.8,
    risk: "low",
    drivers: ["Funding remains contained", "Stablecoin liquidity still supportive"],
  },
  {
    symbol: "BCH",
    setup: "Lagging beta catch-up",
    score: 64.2,
    risk: "moderate",
    drivers: ["Open interest stable", "Spot participation improving"],
  },
];

const risks: RiskRow[] = [
  {
    symbol: "BTC",
    setup: "Local fake breakout",
    score: 61.2,
    hazard: "Longs building into resistance",
    drivers: ["Crowding percentile elevated", "Whale inflow to exchanges"],
  },
  {
    symbol: "SOL",
    setup: "Long flush risk",
    score: 58.7,
    hazard: "Momentum weakened while leverage stayed active",
    drivers: ["Short-term trend softening", "Crowding not fully reset"],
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
    { symbol: "BTC", funding: -0.00006, openInterestZ: 1.3, liquidationProximity: 77, score: 45.7 },
    { symbol: "ETH", funding: 0.00003, openInterestZ: 1.7, liquidationProximity: 85, score: 49.8 },
    { symbol: "SOL", funding: -0.0001, openInterestZ: 1.8, liquidationProximity: 57, score: 46.5 },
    { symbol: "NEAR", funding: 0.00008, openInterestZ: 0.9, liquidationProximity: 62, score: 41.2 },
    { symbol: "BCH", funding: 0.00001, openInterestZ: 1.1, liquidationProximity: 69, score: 43.6 },
  ],
  liquidationClusters: [
    { symbol: "ETH", longLiq1h: 31_400_000, shortLiq1h: 55_800_000, proximity: 85, bias: "short-squeeze" },
    { symbol: "BTC", longLiq1h: 32_300_000, shortLiq1h: 55_800_000, proximity: 77, bias: "short-squeeze" },
    { symbol: "BCH", longLiq1h: 8_900_000, shortLiq1h: 11_700_000, proximity: 69, bias: "short-squeeze" },
  ],
  opportunities,
  risks,
};

export const mockAlerts: AlertEvent[] = [
  {
    id: 1,
    severity: "warning",
    title: "ETH leverage cluster nearby",
    body: "Short liquidation density increased while spot participation remains stable.",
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
    stablecoinNetflow: asset.symbol === "ETH" ? 182_000_000 : 74_000_000,
    exchangeNetflow: asset.symbol === "BTC" ? 38_000_000 : -26_000_000,
    bridgeInflow: asset.symbol === "NEAR" ? 61_000_000 : 21_000_000,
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
      longShortRatio: overview.symbol === "SOL" ? 1.14 : 1.03,
      shortLiquidations1h: overview.symbol === "ETH" ? 55_800_000 : 8_400_000,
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
