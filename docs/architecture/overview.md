# Architecture Overview

## Layers

1. Ingestion: exchange streams and analytics APIs
2. Normalization: symbol, chain, timeframe, and currency alignment
3. Signal engine: explainable scoring
4. Serving: REST, WebSocket, and cached panels
5. Presentation: operator dashboard pages

## Current bootstrap

- Mock provider abstraction is wired end-to-end.
- Database schema is Timescale-ready.
- Frontend pages are connected to backend contracts with fallback mocks.
- Worker cadence is aligned to the Phase-1 plan.

