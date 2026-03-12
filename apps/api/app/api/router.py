from fastapi import APIRouter

from app.api.routes import arbitrage, backtests, features, health, portfolio, predictions, regime, risk, signals, status


api_router = APIRouter()
api_router.include_router(health.router, tags=["system"])
api_router.include_router(status.router, tags=["system"])
api_router.include_router(features.router)
api_router.include_router(arbitrage.router)
api_router.include_router(backtests.router)
api_router.include_router(signals.router)
api_router.include_router(predictions.router)
api_router.include_router(portfolio.router)
api_router.include_router(regime.router)
api_router.include_router(risk.router)
