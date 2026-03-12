"use client";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="mx-auto flex min-h-[60vh] max-w-3xl items-center justify-center px-4">
      <div className="w-full rounded-[32px] border border-rose-400/20 bg-rose-500/5 p-8 shadow-panel">
        <p className="font-mono text-[11px] uppercase tracking-[0.34em] text-rose-200">Live data unavailable</p>
        <h1 className="mt-4 text-3xl font-semibold text-ink">The dashboard could not reach the API, so mock fallback was blocked.</h1>
        <p className="mt-4 text-sm leading-7 text-muted">
          Start the API service on <span className="text-ink">http://localhost:8000</span>, then reload. If you explicitly want mock
          data for UI work, set <span className="text-ink">NEXT_PUBLIC_ALLOW_MOCK_FALLBACK=true</span>.
        </p>
        <p className="mt-4 rounded-2xl border border-white/10 bg-white/[0.03] px-4 py-3 text-sm text-muted">{error.message}</p>
        <button
          type="button"
          onClick={() => reset()}
          className="mt-6 rounded-full bg-bull px-5 py-3 text-sm font-medium text-canvas transition hover:bg-bull/90"
        >
          Retry live fetch
        </button>
      </div>
    </div>
  );
}
