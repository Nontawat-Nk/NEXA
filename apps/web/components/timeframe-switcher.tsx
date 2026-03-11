"use client";

import { useDashboardStore } from "@/lib/store";
import { cn } from "@/lib/utils";

const timeframes = ["15m", "1h", "4h", "1d"];

export function TimeframeSwitcher() {
  const timeframe = useDashboardStore((state) => state.timeframe);
  const setTimeframe = useDashboardStore((state) => state.setTimeframe);

  return (
    <div className="flex rounded-full border border-white/10 bg-white/5 p-1">
      {timeframes.map((item) => (
        <button
          key={item}
          type="button"
          onClick={() => setTimeframe(item)}
          className={cn(
            "rounded-full px-3 py-2 font-mono text-xs uppercase tracking-[0.24em] text-muted transition",
            timeframe === item && "bg-white/10 text-ink",
          )}
        >
          {item}
        </button>
      ))}
    </div>
  );
}

