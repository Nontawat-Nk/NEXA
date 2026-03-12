# NEXA API

Infrastructure baseline for the backend service:

- typed settings
- environment loading from repository root or `apps/api/.env`
- SQLAlchemy engine and session management
- Alembic migration scaffolding
- FastAPI bootstrap with `/health` and `/status`
- market data ingestion modules under `app.market_data`

## Local market data commands

```powershell
cd apps/api
.venv\Scripts\python.exe -m app.market_data.scripts.backfill_binance --symbols BTCUSDT,ETHUSDT --intervals 1m --start-time 2026-03-01T00:00:00Z
.venv\Scripts\python.exe -m app.market_data.scripts.run_binance_live --symbols BTCUSDT,ETHUSDT --intervals 1m --depth-levels 20 --depth-speed-ms 100
```
