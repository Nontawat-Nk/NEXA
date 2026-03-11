export const chartTheme = {
  background: "transparent",
  textColor: "#d9e6f2",
  gridColor: "rgba(151, 173, 197, 0.14)",
  bull: "#2dd4bf",
  risk: "#fb7185",
  warn: "#f59e0b",
  neutral: "#60a5fa"
} as const;

export function scoreToColor(score: number): string {
  if (score >= 75) return "#2dd4bf";
  if (score >= 55) return "#60a5fa";
  if (score >= 40) return "#f59e0b";
  return "#fb7185";
}

