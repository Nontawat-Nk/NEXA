PYTHON ?= python
API_DIR := apps/api
DASHBOARD_DIR := apps/dashboard

.PHONY: api-install api-dev api-test api-import-check dashboard-install dashboard-dev db-up infra-up db-migrate market-backfill market-live compose-up compose-down compose-logs

api-install:
	cd $(API_DIR) && $(PYTHON) -m pip install -e '.[dev]'

api-dev:
	cd $(API_DIR) && $(PYTHON) -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

api-test:
	cd $(API_DIR) && $(PYTHON) -m pytest -q

api-import-check:
	cd $(API_DIR) && $(PYTHON) -c "import app.main; print('api import ok')"

dashboard-install:
	cd $(DASHBOARD_DIR) && $(PYTHON) -m pip install -e '.[dev]'

dashboard-dev:
	cd $(DASHBOARD_DIR) && $(PYTHON) -m streamlit run dashboard_app/Home.py

db-up:
	docker compose up -d db

infra-up:
	docker compose up -d db redis

db-migrate:
	cd $(API_DIR) && $(PYTHON) -m alembic upgrade head

market-backfill:
	cd $(API_DIR) && $(PYTHON) -m app.market_data.scripts.backfill_binance

market-live:
	cd $(API_DIR) && $(PYTHON) -m app.market_data.scripts.run_binance_live

compose-up:
	docker compose up --build

compose-down:
	docker compose down --remove-orphans

compose-logs:
	docker compose logs -f
