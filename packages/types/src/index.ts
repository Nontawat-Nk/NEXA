export type ScoreTone = "bullish" | "neutral" | "warning" | "risk";

export interface ScoreReason {
  label: string;
  value: number;
  contribution: number;
}

export interface ExplainedScore {
  score: number;
  tone: ScoreTone;
  reasons: string[];
  breakdown: ScoreReason[];
}

export interface MarketRegimeSnapshot {
  ts: string;
  regime: "risk_on" | "neutral" | "risk_off" | "euphoric" | "flush";
  confidence: number;
  btcTrendScore: number;
  altStrengthScore: number;
  leverageHeatScore: number;
  stablecoinLiquidityScore: number;
  onchainParticipationScore: number;
  reasons: string[];
}

export interface OpportunityRow {
  symbol: string;
  setup: string;
  score: number;
  risk: "low" | "moderate" | "high";
  drivers: string[];
}

export interface RiskRow {
  symbol: string;
  setup: string;
  score: number;
  hazard: string;
  drivers: string[];
}

export interface SectorHeatmapCell {
  name: string;
  score: number;
  rsVsBtc: number;
  delta24h: number;
}

export interface ChainHeatmapCell {
  name: string;
  score: number;
  stablecoinFlow: number;
  tvlDelta7d: number;
}

export interface AssetOverview {
  symbol: string;
  name: string;
  price: number;
  change24h: number;
  marketCap: number;
  fundingRate: number;
  openInterest: number;
  volume24h: number;
  compositeScore: number;
  chain: string;
  sector: string;
}

export interface OhlcvPoint {
  ts: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface AssetSignalSnapshot {
  symbol: string;
  timeframe: string;
  squeezeRiskScore: number;
  accumulationScore: number;
  distributionScore: number;
  momentumScore: number;
  relativeStrengthScore: number;
  crowdingScore: number;
  onchainScore: number;
  compositeScore: number;
  reasons: string[];
}

export interface FlowSnapshot {
  stablecoinNetflow: number;
  exchangeNetflow: number;
  bridgeInflow: number;
  whaleBias: "accumulating" | "distributing" | "mixed";
}

export interface AssetDetail {
  overview: AssetOverview;
  ohlcv: OhlcvPoint[];
  derivatives: {
    openInterest: number;
    fundingRate: number;
    longShortRatio: number;
    shortLiquidations1h: number;
    longLiquidations1h: number;
  };
  flows: FlowSnapshot;
  signal: AssetSignalSnapshot;
  orderbook: {
    bidDepth1pct: number;
    askDepth1pct: number;
    imbalance1pct: number;
    spreadBps: number;
  };
}

export interface MarketOverview {
  regime: MarketRegimeSnapshot;
  assets: AssetOverview[];
  opportunities: OpportunityRow[];
  risks: RiskRow[];
  sectors: SectorHeatmapCell[];
  chains: ChainHeatmapCell[];
}

export interface ScatterPoint {
  symbol: string;
  funding: number;
  openInterestZ: number;
  liquidationProximity: number;
  score: number;
}

export interface LiquidationCluster {
  symbol: string;
  longLiq1h: number;
  shortLiq1h: number;
  proximity: number;
  bias: string;
}

export interface AlertEvent {
  id: number;
  severity: "info" | "warning" | "critical";
  title: string;
  body: string;
  firedAt: string;
}

