"use client";

import { create } from "zustand";

type DashboardState = {
  timeframe: string;
  selectedSymbol: string;
  watchlistOnly: boolean;
  setTimeframe: (timeframe: string) => void;
  setSelectedSymbol: (symbol: string) => void;
  toggleWatchlistOnly: () => void;
};

export const useDashboardStore = create<DashboardState>((set) => ({
  timeframe: "1h",
  selectedSymbol: "BTC",
  watchlistOnly: false,
  setTimeframe: (timeframe) => set({ timeframe }),
  setSelectedSymbol: (selectedSymbol) => set({ selectedSymbol }),
  toggleWatchlistOnly: () => set((state) => ({ watchlistOnly: !state.watchlistOnly })),
}));

