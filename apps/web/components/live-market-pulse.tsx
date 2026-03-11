"use client";

import { useEffect, useState } from "react";

import { getMarketWsUrl } from "@/lib/api";

type MarketPulse = {
  ts: string;
  regime?: { regime: string; confidence: number };
  opportunities?: { symbol: string; setup: string }[];
};

export function LiveMarketPulse() {
  const [pulse, setPulse] = useState<MarketPulse | null>(null);

  useEffect(() => {
    const socket = new WebSocket(getMarketWsUrl("/ws/market"));
    socket.onmessage = (event) => {
      const next = JSON.parse(event.data) as MarketPulse;
      setPulse(next);
    };
    return () => socket.close();
  }, []);

  return (
    <div className="panel-sheen rounded-[28px] border border-border p-5 shadow-panel">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.28em] text-muted">Realtime pulse</p>
          <p className="mt-2 text-2xl font-semibold text-ink">{pulse?.regime?.regime ?? "Waiting for stream..."}</p>
          <p className="mt-2 text-sm text-muted">
            {pulse?.opportunities?.[0]
              ? `${pulse.opportunities[0].symbol} currently leads the board with a ${pulse.opportunities[0].setup.toLowerCase()} setup.`
              : "Streaming market state and top opportunities every 1.5s."}
          </p>
        </div>
        <div className="rounded-full border border-white/10 bg-white/5 px-4 py-2 font-mono text-xs uppercase tracking-[0.24em] text-muted">
          Confidence {pulse?.regime?.confidence?.toFixed(1) ?? "--"}
        </div>
      </div>
    </div>
  );
}
