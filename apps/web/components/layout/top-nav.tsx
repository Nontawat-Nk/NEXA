import Link from "next/link";
import { Bell, CandlestickChart, GitBranchPlus, Radar, ShieldAlert } from "lucide-react";

import { TimeframeSwitcher } from "@/components/timeframe-switcher";

const navItems = [
  { href: "/", label: "Regime", icon: CandlestickChart },
  { href: "/flows", label: "Capital Flow", icon: GitBranchPlus },
  { href: "/radar", label: "Trade Radar", icon: Radar },
  { href: "/alerts", label: "Alerts", icon: ShieldAlert },
];

export function TopNav() {
  return (
    <header className="sticky top-0 z-50 border-b border-border/80 bg-canvas/85 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-4 sm:px-6 lg:px-8 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex items-center gap-6">
          <Link href="/" className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-bull/25 to-neutral/25 ring-1 ring-white/10">
              <span className="font-mono text-sm font-medium tracking-[0.28em] text-bull">NX</span>
            </div>
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.35em] text-muted">Crypto Market Intelligence</p>
              <p className="text-lg font-semibold text-gradient">NEXA Terminal</p>
            </div>
          </Link>
          <nav className="hidden items-center gap-2 lg:flex">
            {navItems.map(({ href, label, icon: Icon }) => (
              <Link
                key={href}
                href={href}
                className="inline-flex items-center gap-2 rounded-full border border-white/5 bg-white/5 px-4 py-2 text-sm text-muted transition hover:border-neutral/40 hover:text-ink"
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            ))}
          </nav>
        </div>
        <div className="flex items-center gap-3">
          <TimeframeSwitcher />
          <button className="inline-flex h-11 items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 text-sm text-muted transition hover:text-ink">
            <Bell className="h-4 w-4" />
            Alert Feed
          </button>
        </div>
      </div>
    </header>
  );
}

