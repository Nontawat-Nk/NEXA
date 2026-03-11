import { ArrowDownRight, ArrowUpRight } from "lucide-react";

import { cn, toneFromScore } from "@/lib/utils";

const toneStyles = {
  bull: "text-bull bg-bull/10 ring-bull/20",
  neutral: "text-neutral bg-neutral/10 ring-neutral/20",
  watch: "text-watch bg-watch/10 ring-watch/20",
  risk: "text-risk bg-risk/10 ring-risk/20",
};

export function MetricCard({
  label,
  value,
  delta,
  score,
  subtitle,
}: {
  label: string;
  value: string;
  delta?: string;
  score?: number;
  subtitle?: string;
}) {
  const tone = toneFromScore(score ?? 60);
  const positive = !delta || delta.startsWith("+");

  return (
    <div className="panel-sheen rounded-[28px] border border-border p-5 shadow-panel">
      <p className="font-mono text-[11px] uppercase tracking-[0.28em] text-muted">{label}</p>
      <div className="mt-4 flex items-end justify-between gap-3">
        <div>
          <p className="text-3xl font-semibold text-ink">{value}</p>
          {subtitle ? <p className="mt-2 text-sm text-muted">{subtitle}</p> : null}
        </div>
        {delta ? (
          <span
            className={cn(
              "inline-flex items-center gap-1 rounded-full px-3 py-2 text-xs font-medium ring-1",
              positive ? "bg-bull/10 text-bull ring-bull/20" : "bg-risk/10 text-risk ring-risk/20",
            )}
          >
            {positive ? <ArrowUpRight className="h-3.5 w-3.5" /> : <ArrowDownRight className="h-3.5 w-3.5" />}
            {delta}
          </span>
        ) : (
          <span className={cn("inline-flex rounded-full px-3 py-2 text-xs font-medium ring-1", toneStyles[tone])}>
            Score {score?.toFixed(0) ?? "n/a"}
          </span>
        )}
      </div>
    </div>
  );
}

