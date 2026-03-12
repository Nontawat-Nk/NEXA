from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.backtests import BacktestRunDetailResponse, BacktestRunListItemResponse
from app.services.backtest_service import build_backtest_run_detail_response, build_backtest_run_list_response


settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/backtests", tags=["backtests"])


@router.get("/runs", response_model=list[BacktestRunListItemResponse])
def backtest_runs() -> list[BacktestRunListItemResponse]:
    return build_backtest_run_list_response(settings)


@router.get("/runs/{run_name}", response_model=BacktestRunDetailResponse)
def backtest_run_detail(run_name: str) -> BacktestRunDetailResponse:
    return build_backtest_run_detail_response(settings, run_name=run_name)
