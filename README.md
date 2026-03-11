# NEXA

NEXA is a foundation monorepo for a crypto market intelligence platform focused on four realtime questions:

1. What regime is the market in right now?
2. Which side of leverage is too crowded?
3. Where is capital rotating across chains, sectors, and assets?
4. Which setups are attractive and which ones look liquidation-prone?

This repository ships a Phase-1 bootstrap that is ready to extend:

- `apps/web`: Next.js App Router dashboard
- `apps/api`: FastAPI market intelligence API with mock/live provider abstraction
- `apps/worker`: scheduler-first ingestion and recompute worker
- `infra/sql`: PostgreSQL + TimescaleDB schema, views, and seeds
- `infra/docker`: container definitions for local orchestration
- `packages/types`: shared frontend DTOs
- `packages/charts`: chart theming helpers

## Included now

- Regime dashboard, capital flow map, trade radar, asset drilldown, and alerts center pages
- REST endpoints for market overview, assets, capital flow, radar, alerts, and watchlists
- WebSocket endpoints for market, asset, alerts, and watchlist streams
- Mock adapters for Binance, CoinGlass, CoinGecko, DefiLlama, Dune, and Glassnode
- Explainable signal engine with regime, squeeze risk, accumulation, distribution, momentum, crowding, and relative strength scoring
- Timescale-ready SQL schema covering dimensions, market data, on-chain flows, fundamentals, signals, and alerts

## Quick start

### 1. Install frontend workspace deps

```powershell
npm install
```

### 2. Run the web app

```powershell
npm run dev:web
```

The UI will fall back to local mock data if the API is not running.

### 3. Run the API

Python 3.11+ is the target runtime.

```powershell
cd apps/api
python -m venv .venv
.venv\Scripts\activate
pip install -e .
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Run the worker

```powershell
cd apps/worker
python -m venv .venv
.venv\Scripts\activate
pip install -e .
python -m worker_app.main
```

### 5. Run the full stack with Docker Compose

```powershell
docker compose up --build
```

## Key routes

### Web

- `/`
- `/flows`
- `/radar`
- `/assets/BTC`
- `/alerts`

### API

- `/api/v1/health`
- `/api/v1/market/regime`
- `/api/v1/market/overview`
- `/api/v1/market/capital-flow`
- `/api/v1/market/radar`
- `/api/v1/assets`
- `/api/v1/assets/{symbol}`
- `/api/v1/alerts/feed`
- `/ws/market`
- `/ws/assets/{symbol}`
- `/ws/alerts`
- `/ws/watchlist/{id}`

## Environment files

Copy these as needed:

- `.env.example`
- `apps/web/.env.example`
- `apps/api/.env.example`
- `apps/worker/.env.example`

## Notes

- The default mode is `mock`, so the app is usable immediately without external API keys.
- Live adapters are intentionally stubbed behind `DATA_PROVIDER_MODE=live` so the provider layer can be implemented incrementally without changing API consumers.
- The worker currently acts as a scheduler/poller foundation; persistence and queue fan-out can be layered in next.

## Recommended next steps

1. Wire live provider clients for Binance and CoinGlass first.
2. Persist raw snapshots and derived scores into TimescaleDB.
3. Add auth plus row-level alert and watchlist ownership.
4. Add backfill, freshness monitors, and alert delivery integrations.
