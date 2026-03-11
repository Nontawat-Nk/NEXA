"use client";

import ReactECharts from "echarts-for-react";

type SankeyRow = {
  source: string;
  target: string;
  value: number;
};

export function SankeyChart({ rows }: { rows: SankeyRow[] }) {
  const nodes = Array.from(new Set(rows.flatMap((row) => [row.source, row.target]))).map((name) => ({ name }));

  return (
    <ReactECharts
      style={{ height: 360 }}
      option={{
        backgroundColor: "transparent",
        tooltip: { trigger: "item", triggerOn: "mousemove" },
        series: [
          {
            type: "sankey",
            data: nodes,
            links: rows,
            emphasis: { focus: "adjacency" },
            lineStyle: { color: "gradient", curveness: 0.5 },
            itemStyle: {
              color: "#60a5fa",
              borderColor: "rgba(255,255,255,0.12)",
            },
            label: { color: "#d9e6f2" },
          },
        ],
      }}
    />
  );
}

