import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatMoney(value: number): string {
  return new Intl.NumberFormat("en-US", {
    notation: value >= 1_000_000 ? "compact" : "standard",
    maximumFractionDigits: value < 1 ? 6 : 2,
    style: "currency",
    currency: "USD",
  }).format(value);
}

export function formatPercent(value: number, digits = 2): string {
  return `${value >= 0 ? "+" : ""}${value.toFixed(digits)}%`;
}

export function toneFromScore(score: number): "bull" | "neutral" | "watch" | "risk" {
  if (score >= 75) return "bull";
  if (score >= 55) return "neutral";
  if (score >= 40) return "watch";
  return "risk";
}

