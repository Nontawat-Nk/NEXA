from __future__ import annotations

import json
from pathlib import Path

from fastapi import HTTPException

from app.core.config import REPO_ROOT, Settings
from app.schemas.backtests import BacktestRunDetailResponse, BacktestRunListItemResponse, BacktestRunResultResponse, WalkForwardWindowSummaryResponse


def build_backtest_run_list_response(settings: Settings) -> list[BacktestRunListItemResponse]:
    root = _artifact_root(settings)
    if not root.exists():
        return []

    runs: list[BacktestRunListItemResponse] = []
    for directory in sorted([item for item in root.iterdir() if item.is_dir()], reverse=True):
        manifest_path = directory / "manifest.json"
        summary_path = directory / "portfolio" / "summary.json"
        if not manifest_path.exists() or not summary_path.exists():
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        portfolio = BacktestRunResultResponse.model_validate_json(summary_path.read_text(encoding="utf-8"))
        runs.append(
            BacktestRunListItemResponse(
                run_name=manifest["run_name"],
                strategies=[Path(path).name for path in manifest.get("strategy_dirs", [])],
                has_walk_forward=bool(manifest.get("walk_forward_dir")),
                generated_at=portfolio.end_time,
                portfolio=portfolio,
            )
        )
    return runs


def build_backtest_run_detail_response(settings: Settings, *, run_name: str) -> BacktestRunDetailResponse:
    run_dir = (_artifact_root(settings) / run_name).resolve()
    if _artifact_root(settings) not in run_dir.parents or not run_dir.exists():
        raise HTTPException(status_code=404, detail=f"Backtest run not found: {run_name}")

    manifest_path = run_dir / "manifest.json"
    summary_path = run_dir / "portfolio" / "summary.json"
    if not manifest_path.exists() or not summary_path.exists():
        raise HTTPException(status_code=404, detail=f"Backtest run is incomplete: {run_name}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    portfolio = BacktestRunResultResponse.model_validate_json(summary_path.read_text(encoding="utf-8"))

    walk_forward_path = run_dir / "walk_forward" / "summary.json"
    walk_forward: list[WalkForwardWindowSummaryResponse] = []
    if walk_forward_path.exists():
        payload = json.loads(walk_forward_path.read_text(encoding="utf-8"))
        walk_forward = [WalkForwardWindowSummaryResponse.model_validate(item) for item in payload]

    return BacktestRunDetailResponse(
        run_name=manifest["run_name"],
        strategies=[Path(path).name for path in manifest.get("strategy_dirs", [])],
        has_walk_forward=bool(manifest.get("walk_forward_dir")),
        portfolio=portfolio,
        walk_forward=walk_forward,
    )


def _artifact_root(settings: Settings) -> Path:
    root = Path(settings.backtest_artifact_root)
    return root if root.is_absolute() else (REPO_ROOT / root).resolve()
