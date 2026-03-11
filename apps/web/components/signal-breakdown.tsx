import type { AssetSignalSnapshot } from "@crypto-intel/types";

import { toneFromScore } from "@/lib/utils";

const toneMap = {
  bull: "text-bull",
  neutral: "text-neutral",
  watch: "text-watch",
  risk: "text-risk",
};

export function SignalBreakdown({ signal }: { signal: AssetSignalSnapshot }) {
  const items = [
    ["Squeeze Risk", signal.squeezeRiskScore],
    ["Accumulation", signal.accumulationScore],
    ["Distribution", signal.distributionScore],
    ["Momentum", signal.momentumScore],
    ["Relative Strength", signal.relativeStrengthScore],
    ["Crowding", signal.crowdingScore],
    ["On-chain", signal.onchainScore],
  ] as const;

  return (
    <div className="space-y-4">
      {items.map(([label, value]) => {
        const tone = toneFromScore(value);
        return (
          <div key={label}>
            <div className="mb-2 flex items-center justify-between text-sm">
              <span className="text-muted">{label}</span>
              <span className={toneMap[tone]}>{value.toFixed(1)}</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-white/6">
              <div className="h-full rounded-full bg-gradient-to-r from-neutral to-bull" style={{ width: `${value}%` }} />
            </div>
          </div>
        );
      })}
      <div className="rounded-[20px] border border-white/6 bg-white/[0.03] p-4">
        <p className="font-mono text-[11px] uppercase tracking-[0.24em] text-muted">Explainability</p>
        <ul className="mt-3 space-y-2 text-sm leading-6 text-ink/85">
          {signal.reasons.map((reason) => (
            <li key={reason}>• {reason}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
