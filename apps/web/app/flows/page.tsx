import { AutoRefresh } from "@/components/auto-refresh";
import { SankeyChart } from "@/components/charts/sankey-chart";
import { SectionCard } from "@/components/section-card";
import { SimpleTable } from "@/components/simple-table";
import { getCapitalFlow } from "@/lib/api";
import { formatMoney, formatPercent } from "@/lib/utils";

export const dynamic = "force-dynamic";

export default async function CapitalFlowPage() {
  const flow = await getCapitalFlow();

  const sankeyRows = [
    { source: "Stablecoins", target: "Ethereum", value: 180 },
    { source: "Stablecoins", target: "Solana", value: 140 },
    { source: "Stablecoins", target: "Base", value: 100 },
    { source: "Ethereum", target: "DeFi", value: 110 },
    { source: "Ethereum", target: "RWA", value: 75 },
    { source: "Solana", target: "AI", value: 95 },
    { source: "Solana", target: "Meme", value: 82 },
    { source: "Base", target: "DeFi", value: 68 },
  ];

  return (
    <div className="space-y-6">
      <AutoRefresh intervalMs={20000} />
      <section className="panel-sheen rounded-[34px] border border-border p-7 shadow-panel">
        <p className="font-mono text-[11px] uppercase tracking-[0.34em] text-muted">Capital flow map</p>
        <h1 className="mt-4 text-4xl font-semibold text-ink">Trace liquidity from stablecoins into chains, sectors, and protocols.</h1>
        <p className="mt-4 max-w-3xl text-base leading-7 text-muted">
          This page is tuned for the second question operators ask after regime: where is money actually moving right now?
        </p>
      </section>

      <section className="grid gap-6 xl:grid-cols-[1.35fr_0.95fr]">
        <SectionCard title="Stablecoin → Chain → Sector" eyebrow="Sankey">
          <SankeyChart rows={sankeyRows} />
        </SectionCard>
        <SectionCard title="Chain Scoreboard" eyebrow="Leadership">
          <div className="space-y-4">
            {flow.chains.map((chain) => (
              <div key={chain.name} className="rounded-[20px] border border-white/6 bg-white/[0.03] p-4">
                <div className="flex items-center justify-between gap-4">
                  <div>
                    <p className="text-lg font-medium text-ink">{chain.name}</p>
                    <p className="text-sm text-muted">Stablecoin flow {formatMoney(chain.stablecoinFlow)}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-xl font-semibold text-bull">{chain.score.toFixed(1)}</p>
                    <p className="text-sm text-muted">{formatPercent(chain.tvlDelta7d)}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </SectionCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <SectionCard title="Bridge Flow Table" eyebrow="Cross-chain transfer">
          <SimpleTable
            columns={[
              { header: "Route", key: "route", render: (row) => `${row.from_chain} → ${row.to_chain}` },
              { header: "Amount", key: "amount", render: (row) => formatMoney(row.amount_usd) },
              { header: "24h Delta", key: "delta", render: (row) => formatPercent(row.delta_24h) },
            ]}
            rows={flow.bridge_flows}
          />
        </SectionCard>
        <SectionCard title="Protocol Momentum Leaders" eyebrow="Fees / revenue / TVL acceleration">
          <SimpleTable
            columns={[
              { header: "Protocol", key: "protocol", render: (row) => row.protocol },
              { header: "Chain", key: "chain", render: (row) => row.chain },
              { header: "Delta", key: "delta", render: (row) => formatPercent(row.metric_delta) },
              { header: "Score", key: "score", render: (row) => row.score.toFixed(1) },
            ]}
            rows={flow.protocol_leaders}
          />
        </SectionCard>
      </section>

      <SectionCard title="Narrative Heat Timeline" eyebrow="Narrative momentum">
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {flow.narratives.map((narrative) => (
            <div key={narrative.narrative} className="rounded-[24px] border border-white/6 bg-white/[0.03] p-5">
              <p className="font-mono text-[11px] uppercase tracking-[0.28em] text-muted">{narrative.narrative}</p>
              <p className="mt-3 text-3xl font-semibold text-ink">{narrative.intensity.toFixed(0)}</p>
              <p className="mt-2 text-sm text-muted">{formatPercent(narrative.delta_24h)} vs prior day</p>
            </div>
          ))}
        </div>
      </SectionCard>
    </div>
  );
}
