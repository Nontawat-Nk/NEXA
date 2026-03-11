"use client";

import { useEffect, useState } from "react";

import { getMarketWsUrl } from "@/lib/api";

type LiveAlert = {
  id: number;
  title: string;
  body: string;
  severity: string;
  fired_at?: string;
};

export function LiveAlertFeed() {
  const [alerts, setAlerts] = useState<LiveAlert[]>([]);

  useEffect(() => {
    const socket = new WebSocket(getMarketWsUrl("/ws/alerts"));
    socket.onmessage = (event) => {
      const next = JSON.parse(event.data) as LiveAlert;
      setAlerts((current) => [next, ...current].slice(0, 5));
    };
    return () => socket.close();
  }, []);

  return (
    <div className="space-y-3">
      {alerts.length === 0 ? (
        <div className="rounded-[22px] border border-dashed border-white/10 px-4 py-6 text-sm text-muted">
          Waiting for live alerts stream...
        </div>
      ) : (
        alerts.map((alert) => (
          <div key={`${alert.id}-${alert.title}`} className="rounded-[22px] border border-white/6 bg-white/[0.03] p-4">
            <div className="flex items-center justify-between gap-3">
              <p className="font-medium text-ink">{alert.title}</p>
              <span className="font-mono text-[11px] uppercase tracking-[0.24em] text-muted">{alert.severity}</span>
            </div>
            <p className="mt-2 text-sm leading-6 text-muted">{alert.body}</p>
          </div>
        ))
      )}
    </div>
  );
}
