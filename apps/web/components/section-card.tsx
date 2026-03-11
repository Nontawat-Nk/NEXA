import { ReactNode } from "react";

import { cn } from "@/lib/utils";

export function SectionCard({
  title,
  eyebrow,
  description,
  children,
  className,
}: {
  title: string;
  eyebrow?: string;
  description?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={cn("panel-sheen rounded-[28px] border border-border p-5 shadow-panel", className)}>
      <div className="mb-5 flex flex-col gap-1">
        {eyebrow ? <p className="font-mono text-[11px] uppercase tracking-[0.28em] text-muted">{eyebrow}</p> : null}
        <div className="flex items-center justify-between gap-4">
          <h2 className="text-lg font-semibold text-ink">{title}</h2>
        </div>
        {description ? <p className="text-sm leading-6 text-muted">{description}</p> : null}
      </div>
      {children}
    </section>
  );
}

