export function toneLabel(value: number): "bullish" | "neutral" | "risk" {
  if (value >= 70) return "bullish";
  if (value <= 35) return "risk";
  return "neutral";
}
