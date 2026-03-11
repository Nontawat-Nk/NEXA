"use client";

import { useEffect, useRef } from "react";
import { AreaSeries, ColorType, type UTCTimestamp, createChart } from "lightweight-charts";

import type { OhlcvPoint } from "@crypto-intel/types";

export function PriceChart({ points }: { points: OhlcvPoint[] }) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!containerRef.current) return undefined;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: "#90a7bb",
      },
      grid: {
        vertLines: { color: "rgba(145,170,194,0.08)" },
        horzLines: { color: "rgba(145,170,194,0.08)" },
      },
      rightPriceScale: {
        borderColor: "rgba(145,170,194,0.12)",
      },
      timeScale: {
        borderColor: "rgba(145,170,194,0.12)",
      },
      width: containerRef.current.clientWidth,
      height: 320,
    });

    const series = chart.addSeries(AreaSeries, {
      lineColor: "#2dd4bf",
      topColor: "rgba(45, 212, 191, 0.28)",
      bottomColor: "rgba(45, 212, 191, 0.02)",
    });

    series.setData(
      points.map((point) => ({
        time: Math.floor(new Date(point.ts).getTime() / 1000) as UTCTimestamp,
        value: point.close,
      })),
    );

    const resizeObserver = new ResizeObserver(() => {
      if (!containerRef.current) return;
      chart.applyOptions({ width: containerRef.current.clientWidth });
    });

    resizeObserver.observe(containerRef.current);
    return () => {
      resizeObserver.disconnect();
      chart.remove();
    };
  }, [points]);

  return <div ref={containerRef} className="w-full" />;
}
