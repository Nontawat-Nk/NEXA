"use client";

import ReactECharts from "echarts-for-react";

import { scoreToColor } from "@crypto-intel/charts";

type HeatCell = {
  name: string;
  score: number;
  aux: string;
};

export function HeatmapChart({ data }: { data: HeatCell[] }) {
  return (
    <ReactECharts
      style={{ height: 320 }}
      option={{
        backgroundColor: "transparent",
        tooltip: {
          trigger: "item",
          formatter: ({ data }: { data: HeatCell }) => `${data.name}<br/>Score: ${data.score}<br/>${data.aux}`,
        },
        xAxis: {
          type: "category",
          data: data.map((item) => item.name),
          axisLabel: { color: "#90a7bb" },
          axisLine: { lineStyle: { color: "rgba(145,170,194,0.16)" } },
        },
        yAxis: {
          type: "category",
          data: ["Leadership"],
          axisLabel: { color: "#90a7bb" },
          axisLine: { show: false },
          axisTick: { show: false },
        },
        visualMap: {
          min: 0,
          max: 100,
          calculable: false,
          orient: "horizontal",
          left: "center",
          bottom: 0,
          inRange: {
            color: ["#fb7185", "#f59e0b", "#60a5fa", "#2dd4bf"],
          },
          textStyle: { color: "#90a7bb" },
        },
        series: [
          {
            type: "heatmap",
            data: data.map((item, index) => ({
              value: [index, 0, item.score],
              name: item.name,
              score: item.score,
              aux: item.aux,
              itemStyle: { color: scoreToColor(item.score) },
            })),
            label: {
              show: true,
              color: "#06131f",
              formatter: ({ data }: { data: HeatCell & { score: number } }) => `${data.name}\n${data.score.toFixed(0)}`,
            },
          },
        ],
      }}
    />
  );
}

