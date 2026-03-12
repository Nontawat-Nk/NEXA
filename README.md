# NEXA

NEXA currently ships an infrastructure-first backend baseline for a production-oriented crypto trading research and execution platform.

Included in this baseline:

- typed FastAPI settings
- environment loading from repository root `.env` or `apps/api/.env`
- SQLAlchemy engine and session management
- declarative ORM base and runtime-state model
- Alembic migration scaffolding
- `/health` and `/status` endpoints
- Docker and Docker Compose startup for API + Postgres
- Binance market data ingestion for metadata, OHLCV, trades, klines, order book, funding, and open interest
- Streamlit operations dashboard under `apps/dashboard`

Paper trading is the default operating mode.

## Repository layout

- `apps/api`: FastAPI application and Alembic migration config
- `apps/dashboard`: Streamlit dashboard and monitoring UI
- `Dockerfile`: API container image
- `docker-compose.yml`: local API + Postgres stack
- `Makefile`: convenience commands

## Local startup

Python 3.11+ is the target runtime.

1. Copy the environment file.

```powershell
Copy-Item .env.example .env
```

2. Start Postgres and Redis.

```powershell
docker compose up -d db redis
```

3. Create and activate a virtual environment.

```powershell
cd apps/api
python -m venv .venv
.venv\Scripts\activate
```

4. Install API dependencies.

```powershell
pip install -e ".[dev]"
```

5. Run migrations.

```powershell
alembic upgrade head
```

6. Start the API.

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

7. Start the dashboard in a second shell.

```powershell
cd ..\dashboard
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
streamlit run dashboard_app/Home.py
```

## Optional Make targets

From the repository root:

```powershell
make infra-up
make api-install
make db-migrate
make api-dev
make dashboard-dev
make market-backfill
make market-live
```

## Docker Compose startup

1. Copy the environment file.

```powershell
Copy-Item .env.example .env
```

2. Start the stack.

```powershell
docker compose up --build
```

## Endpoints

- `GET /health`
- `GET /status`
- `GET /api/v1/backtests/runs`
- `GET /api/v1/portfolio/journal`
- `GET /api/v1/predictions/latest`
- `GET /docs`

## Market data commands

Historical backfill from the repository root:

```powershell
cd apps/api
.venv\Scripts\python.exe -m app.market_data.scripts.backfill_binance --symbols BTCUSDT,ETHUSDT --intervals 1m,5m --start-time 2026-03-01T00:00:00Z --sync-funding --sync-open-interest
```

Live streaming collector from the repository root:

```powershell
cd apps/api
.venv\Scripts\python.exe -m app.market_data.scripts.run_binance_live --symbols BTCUSDT,ETHUSDT --intervals 1m --depth-levels 20 --depth-speed-ms 100
```

## Verification

After startup:

```powershell
Invoke-WebRequest http://localhost:8000/health
Invoke-WebRequest http://localhost:8000/status
Start-Process http://localhost:8501
```
