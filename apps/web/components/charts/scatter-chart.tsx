"use client";

import ReactECharts from "echarts-for-react";

import type { ScatterPoint } from "@crypto-intel/types";

export function ScatterChart({ points }: { points: ScatterPoint[] }) {
  return (
    <ReactECharts
      style={{ height: 320 }}
      option={{
        backgroundColor: "transparent",
        tooltip: {
          formatter: ({ data }: { data: [number, number, number, string] }) =>
            `${data[3]}<br/>Funding: ${data[0]}<br/>OI z-score: ${data[1]}<br/>Liq proximity: ${data[2]}`,
        },
        xAxis: {
          name: "Funding",
          nameTextStyle: { color: "#90a7bb" },
          axisLabel: { color: "#90a7bb" },
          splitLine: { lineStyle: { color: "rgba(145,170,194,0.12)" } },
        },
        yAxis: {
          name: "OI Z-score",
          nameTextStyle: { color: "#90a7bb" },
          axisLabel: { color: "#90a7bb" },
          splitLine: { lineStyle: { color: "rgba(145,170,194,0.12)" } },
        },
        series: [
          {
            type: "scatter",
            symbolSize: (value: number[]) => Math.max(12, value[2] / 3),
            data: points.map((point) => [point.funding, point.openInterestZ, point.liquidationProximity, point.symbol]),
            itemStyle: {
              color: "#2dd4bf",
              shadowBlur: 16,
              shadowColor: "rgba(45, 212, 191, 0.32)",
            },
          },
        ],
      }}
    />
  );
}

