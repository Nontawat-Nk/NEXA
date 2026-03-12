import { notFound } from "next/navigation";

import { AutoRefresh } from "@/components/auto-refresh";
import { PriceChart } from "@/components/charts/price-chart";
import { MetricCard } from "@/components/metric-card";
import { SectionCard } from "@/components/section-card";
import { SignalBreakdown } from "@/components/signal-breakdown";
import { SimpleTable } from "@/components/simple-table";
import { getAssetDetail } from "@/lib/api";
import { formatMoney, formatPercent } from "@/lib/utils";

export const dynamic = "force-dynamic";

export default async function AssetPage({ params }: { params: Promise<{ symbol: string }> }) {
  const { symbol } = await params;
  const detail = await getAssetDetail(symbol.toUpperCase());

  if (!detail?.overview) {
    notFound();
  }

  return (
    <div className="space-y-6">
      <AutoRefresh intervalMs={10000} />
      <section className="panel-sheen rounded-[34px] border border-border p-7 shadow-panel">
        <p className="font-mono text-[11px] uppercase tracking-[0.34em] text-muted">Asset drilldown</p>
        <div className="mt-4 flex flex-wrap items-end justify-between gap-6">
          <div>
            <h1 className="text-5xl font-semibold text-ink">{detail.overview.symbol}</h1>
            <p className="mt-2 text-lg text-muted">
              {detail.overview.name} · {detail.overview.chain} · {detail.overview.sector}
            </p>
          </div>
          <div className="rounded-[24px] border border-white/6 bg-white/[0.03] px-5 py-4">
            <p className="font-mono text-[11px] uppercase tracking-[0.24em] text-muted">Composite score</p>
            <p className="mt-2 text-3xl font-semibold text-bull">{detail.overview.compositeScore.toFixed(1)}</p>
          </div>
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Price" value={formatMoney(detail.overview.price)} delta={formatPercent(detail.overview.change24h)} />
        <MetricCard label="Funding" value={formatPercent(detail.overview.fundingRate, 3)} score={100 - detail.signal.crowdingScore} />
        <MetricCard label="Open Interest" value={formatMoney(detail.overview.openInterest)} score={detail.signal.momentumScore} />
        <MetricCard label="24h Volume" value={formatMoney(detail.overview.volume24h)} score={detail.signal.relativeStrengthScore} />
      </section>

      <section className="grid gap-6 xl:grid-cols-[1.35fr_0.95fr]">
        <SectionCard title="Price + OI + Funding Context" eyebrow="Execution">
          <PriceChart points={detail.ohlcv} />
        </SectionCard>
        <SectionCard title="Signal Breakdown" eyebrow="Explainability">
          <SignalBreakdown signal={detail.signal} />
        </SectionCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <SectionCard title="Orderbook / Depth / Imbalance" eyebrow="Market microstructure">
          <SimpleTable
            columns={[
              { header: "Metric", key: "metric", render: (row) => row.metric },
              { header: "Value", key: "value", render: (row) => row.value },
            ]}
            rows={[
              { metric: "Bid depth 1%", value: formatMoney(detail.orderbook.bidDepth1pct) },
              { metric: "Ask depth 1%", value: formatMoney(detail.orderbook.askDepth1pct) },
              { metric: "Imbalance 1%", value: detail.orderbook.imbalance1pct.toFixed(2) },
              { metric: "Spread bps", value: detail.orderbook.spreadBps.toFixed(2) },
            ]}
          />
        </SectionCard>
        <SectionCard title="Exchange / Stablecoin Flow" eyebrow="On-chain + venue">
          <SimpleTable
            columns={[
              { header: "Flow", key: "flow", render: (row) => row.flow },
              { header: "Value", key: "value", render: (row) => row.value },
            ]}
            rows={[
              { flow: "Stablecoin netflow", value: formatMoney(detail.flows.stablecoinNetflow) },
              { flow: "Exchange netflow", value: formatMoney(detail.flows.exchangeNetflow) },
              { flow: "Bridge inflow", value: formatMoney(detail.flows.bridgeInflow) },
              { flow: "Whale bias", value: detail.flows.whaleBias },
            ]}
          />
        </SectionCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <SectionCard title="Relative Context" eyebrow="Peers">
          <div className="space-y-4 text-sm text-muted">
            <p>{detail.overview.symbol} is currently outperforming its peer basket on momentum and on-chain participation.</p>
            <p>Sector leadership remains constructive while crowding is elevated but not yet extreme.</p>
          </div>
        </SectionCard>
        <SectionCard title="Unlocks / Hit Rate" eyebrow="Event risk">
          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-[22px] border border-white/6 bg-white/[0.03] p-4">
              <p className="font-mono text-[11px] uppercase tracking-[0.24em] text-muted">Next unlock</p>
              <p className="mt-3 text-xl font-semibold text-ink">7d watch window</p>
              <p className="mt-2 text-sm text-muted">Mock foundation block ready for token unlock and event ingestion.</p>
            </div>
            <div className="rounded-[22px] border border-white/6 bg-white/[0.03] p-4">
              <p className="font-mono text-[11px] uppercase tracking-[0.24em] text-muted">Historical hit rate</p>
              <p className="mt-3 text-xl font-semibold text-ink">63%</p>
              <p className="mt-2 text-sm text-muted">Reserved for phase-4 backtest analytics and signal calibration.</p>
            </div>
          </div>
        </SectionCard>
      </section>
    </div>
  );
}
