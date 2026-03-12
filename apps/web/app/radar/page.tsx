import { AutoRefresh } from "@/components/auto-refresh";
import { ScatterChart } from "@/components/charts/scatter-chart";
import { SectionCard } from "@/components/section-card";
import { SignalBreakdown } from "@/components/signal-breakdown";
import { SimpleTable } from "@/components/simple-table";
import { getAssetDetail, getRadar } from "@/lib/api";
import { formatMoney } from "@/lib/utils";

export const dynamic = "force-dynamic";

export default async function RadarPage() {
  const radar = await getRadar();
  const focusSymbol = radar.opportunities[0]?.symbol ?? "SOL";
  const focus = await getAssetDetail(focusSymbol);

  return (
    <div className="space-y-6">
      <AutoRefresh intervalMs={10000} />
      <section className="panel-sheen rounded-[34px] border border-border p-7 shadow-panel">
        <p className="font-mono text-[11px] uppercase tracking-[0.34em] text-muted">Trade radar</p>
        <h1 className="mt-4 text-4xl font-semibold text-ink">Scan derivatives crowding and find the setups worth tracking now.</h1>
      </section>

      <section className="grid gap-6 xl:grid-cols-[1.35fr_0.95fr]">
        <SectionCard title="Funding vs OI Scatter" eyebrow="Crowding map">
          <ScatterChart points={radar.scatter} />
        </SectionCard>
        <SectionCard title={`${focusSymbol} Signal Explain Panel`} eyebrow="Explainability">
          <SignalBreakdown signal={focus.signal} />
        </SectionCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <SectionCard title="Liquidation Cluster Table" eyebrow="Squeeze zones">
          <SimpleTable
            columns={[
              { header: "Asset", key: "symbol", render: (row) => row.symbol },
              { header: "Long Liq", key: "long", render: (row) => formatMoney(row.longLiq1h) },
              { header: "Short Liq", key: "short", render: (row) => formatMoney(row.shortLiq1h) },
              { header: "Bias", key: "bias", render: (row) => row.bias },
            ]}
            rows={radar.liquidationClusters}
          />
        </SectionCard>
        <SectionCard title="Shortlist" eyebrow="Candidates">
          <SimpleTable
            columns={[
              { header: "Asset", key: "symbol", render: (row) => row.symbol },
              { header: "Setup", key: "setup", render: (row) => row.setup },
              { header: "Score", key: "score", render: (row) => row.score.toFixed(1) },
            ]}
            rows={radar.opportunities}
          />
        </SectionCard>
      </section>
    </div>
  );
}
