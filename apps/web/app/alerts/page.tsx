import { LiveAlertFeed } from "@/components/live-alert-feed";
import { SectionCard } from "@/components/section-card";
import { SimpleTable } from "@/components/simple-table";
import { getAlerts } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function AlertsPage() {
  const alerts = await getAlerts();

  return (
    <div className="space-y-6">
      <section className="panel-sheen rounded-[34px] border border-border p-7 shadow-panel">
        <p className="font-mono text-[11px] uppercase tracking-[0.34em] text-muted">Alerts center</p>
        <h1 className="mt-4 text-4xl font-semibold text-ink">Create, inspect, and stream alert rules without leaving the terminal dashboard flow.</h1>
      </section>

      <section className="grid gap-6 xl:grid-cols-[1.1fr_1fr]">
        <SectionCard title="Rule Builder" eyebrow="Create rule">
          <div className="grid gap-4 md:grid-cols-2">
            <label className="text-sm text-muted">
              <span className="mb-2 block font-mono text-[11px] uppercase tracking-[0.24em]">Scope</span>
              <input defaultValue="SOL" className="w-full rounded-2xl border border-white/10 bg-white/[0.03] px-4 py-3 text-ink outline-none" />
            </label>
            <label className="text-sm text-muted">
              <span className="mb-2 block font-mono text-[11px] uppercase tracking-[0.24em]">Channel</span>
              <input defaultValue="telegram" className="w-full rounded-2xl border border-white/10 bg-white/[0.03] px-4 py-3 text-ink outline-none" />
            </label>
            <label className="md:col-span-2 text-sm text-muted">
              <span className="mb-2 block font-mono text-[11px] uppercase tracking-[0.24em]">Condition</span>
              <textarea
                defaultValue='{"funding_gt": 0.02, "oi_z_gt": 2.0, "timeframe": "1h"}'
                rows={4}
                className="w-full rounded-2xl border border-white/10 bg-white/[0.03] px-4 py-3 text-ink outline-none"
              />
            </label>
            <button className="rounded-full bg-bull px-5 py-3 text-sm font-medium text-canvas">Create alert rule</button>
          </div>
        </SectionCard>
        <SectionCard title="Live Alert Stream" eyebrow="WebSocket">
          <LiveAlertFeed />
        </SectionCard>
      </section>

      <SectionCard title="Recent Fires" eyebrow="Alert feed">
        <SimpleTable
          columns={[
            { header: "Severity", key: "severity", render: (row) => row.severity },
            { header: "Title", key: "title", render: (row) => row.title },
            { header: "Body", key: "body", render: (row) => row.body },
          ]}
          rows={alerts}
        />
      </SectionCard>
    </div>
  );
}
