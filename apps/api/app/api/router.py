from fastapi import APIRouter

from app.api.routes import alerts, assets, chains, health, market, protocols, sectors, watchlists


api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(market.router, prefix="/market", tags=["market"])
api_router.include_router(assets.router, prefix="/assets", tags=["assets"])
api_router.include_router(sectors.router, prefix="/sectors", tags=["sectors"])
api_router.include_router(chains.router, prefix="/chains", tags=["chains"])
api_router.include_router(protocols.router, prefix="/protocols", tags=["protocols"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
api_router.include_router(watchlists.router, prefix="/watchlists", tags=["watchlists"])

