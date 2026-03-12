import Link from "next/link";

import { AutoRefresh } from "@/components/auto-refresh";
import { HeatmapChart } from "@/components/charts/heatmap-chart";
import { PriceChart } from "@/components/charts/price-chart";
import { LiveMarketPulse } from "@/components/live-market-pulse";
import { MetricCard } from "@/components/metric-card";
import { SectionCard } from "@/components/section-card";
import { SimpleTable } from "@/components/simple-table";
import { getApiBaseUrl, getAssetDetail, getDataModeLabel, getMarketOverview } from "@/lib/api";
import { formatMoney, formatPercent } from "@/lib/utils";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  const overview = await getMarketOverview();
  const btc = await getAssetDetail("BTC");
  const latestBtcPoint = btc.ohlcv[btc.ohlcv.length - 1];
  const snapshotLabel = new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "UTC",
  }).format(new Date(latestBtcPoint?.ts ?? overview.regime.ts));

  return (
    <div className="space-y-6">
      <AutoRefresh intervalMs={15000} />
      <section className="grid gap-6 lg:grid-cols-[1.4fr_0.9fr]">
        <div className="panel-sheen rounded-[34px] border border-border p-7 shadow-panel">
          <p className="font-mono text-[11px] uppercase tracking-[0.34em] text-muted">Regime dashboard</p>
          <h1 className="mt-4 max-w-2xl text-4xl font-semibold leading-tight text-ink sm:text-5xl">
            Read market structure, crowding, and capital rotation in under ten seconds.
          </h1>
          <p className="mt-4 max-w-2xl text-base leading-7 text-muted">
            NEXA merges derivatives heat, stablecoin liquidity, chain leadership, and flow context into one operator view.
          </p>
          <div className="mt-5 flex flex-wrap gap-3 text-xs text-muted">
            <span className="rounded-full border border-emerald-400/30 bg-emerald-400/10 px-4 py-2 text-emerald-200">
              Data mode: {getDataModeLabel()}
            </span>
            <span className="rounded-full border border-white/10 bg-white/[0.03] px-4 py-2">
              API: {getApiBaseUrl()}
            </span>
            <span className="rounded-full border border-white/10 bg-white/[0.03] px-4 py-2">BTC snapshot: {snapshotLabel} UTC</span>
          </div>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              href="/radar"
              className="rounded-full bg-bull px-5 py-3 text-sm font-medium text-canvas transition hover:bg-bull/90"
            >
              Open Trade Radar
            </Link>
            <Link
              href="/flows"
              className="rounded-full border border-white/10 bg-white/5 px-5 py-3 text-sm text-ink transition hover:border-neutral/40"
            >
              Inspect Capital Flow
            </Link>
          </div>
        </div>
        <LiveMarketPulse />
      </section>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Market Regime"
          value={overview.regime.regime.replace("_", " ").toUpperCase()}
          score={overview.regime.confidence}
          subtitle={overview.regime.reasons[0]}
        />
        <MetricCard
          label="BTC Trend"
          value={overview.regime.btcTrendScore.toFixed(1)}
          delta={formatPercent(overview.assets[0]?.change24h ?? 0)}
          subtitle="Trend, breadth, and structure blend"
        />
        <MetricCard
          label="Alt Strength"
          value={overview.regime.altStrengthScore.toFixed(1)}
          score={overview.regime.altStrengthScore}
          subtitle="Leadership versus BTC"
        />
        <MetricCard
          label="Leverage Heat"
          value={overview.regime.leverageHeatScore.toFixed(1)}
          score={100 - overview.regime.leverageHeatScore}
          subtitle="Higher means more crowding risk"
        />
      </section>

      <section className="grid gap-6 xl:grid-cols-[1.4fr_1fr]">
        <SectionCard
          title="BTC Market Structure"
          eyebrow="Structure"
          description="Price context for the asset that still anchors cross-market regime."
        >
          <PriceChart points={btc.ohlcv} />
        </SectionCard>
        <SectionCard
          title="Stablecoin Liquidity"
          eyebrow="Liquidity"
          description="Chain-level stablecoin balance changes and where fresh dry powder is landing."
        >
          <div className="space-y-4">
            {overview.chains.map((chain) => (
              <div key={chain.name}>
                <div className="mb-2 flex items-center justify-between text-sm">
                  <span className="text-ink">{chain.name}</span>
                  <span className="text-muted">{formatMoney(chain.stablecoinFlow)}</span>
                </div>
                <div className="h-2 rounded-full bg-white/6">
                  <div className="h-full rounded-full bg-gradient-to-r from-neutral to-bull" style={{ width: `${chain.score}%` }} />
                </div>
              </div>
            ))}
          </div>
        </SectionCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <SectionCard
          title="Sector Rotation Heatmap"
          eyebrow="Leadership"
          description="Sorted by composite score, not alphabetically, so the board tells you where attention is actually going."
        >
          <HeatmapChart
            data={overview.sectors.map((sector) => ({
              name: sector.name,
              score: sector.score,
              aux: `RS vs BTC ${formatPercent(sector.rsVsBtc)}`,
            }))}
          />
        </SectionCard>
        <SectionCard
          title="Chain Flow Heatmap"
          eyebrow="Cross-chain"
          description="Use this to see which execution environments are attracting liquidity and improving fundamentals."
        >
          <HeatmapChart
            data={overview.chains.map((chain) => ({
              name: chain.name,
              score: chain.score,
              aux: `Stablecoin ${formatMoney(chain.stablecoinFlow)}`,
            }))}
          />
        </SectionCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <SectionCard title="Top Opportunities" eyebrow="Setup board">
          <SimpleTable
            columns={[
              { header: "Asset", key: "symbol", render: (row) => <Link href={`/assets/${row.symbol}`}>{row.symbol}</Link> },
              { header: "Setup", key: "setup", render: (row) => row.setup },
              { header: "Score", key: "score", render: (row) => row.score.toFixed(1) },
              { header: "Drivers", key: "drivers", render: (row) => row.drivers.join(" | ") },
            ]}
            rows={overview.opportunities}
          />
        </SectionCard>
        <SectionCard title="Top Risks" eyebrow="Crowding board">
          <SimpleTable
            columns={[
              { header: "Asset", key: "symbol", render: (row) => <Link href={`/assets/${row.symbol}`}>{row.symbol}</Link> },
              { header: "Risk", key: "setup", render: (row) => row.setup },
              { header: "Score", key: "score", render: (row) => row.score.toFixed(1) },
              { header: "Hazard", key: "hazard", render: (row) => row.hazard },
            ]}
            rows={overview.risks}
          />
        </SectionCard>
      </section>
    </div>
  );
}
