from __future__ import annotations

import csv
import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from app.backtesting.config import BacktestConfig
from app.backtesting.types import BacktestRunResult, BacktestSuiteResult, BreakdownMetrics, EquityPoint


def save_backtest_report(
    *,
    suite: BacktestSuiteResult,
    config: BacktestConfig,
    output_dir: Path,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_json(output_dir / "config.resolved.json", _serialize(config.model_dump(mode="python")))

    manifest = {
        "run_name": suite.run_name,
        "portfolio_dir": "portfolio",
        "strategy_dirs": [f"strategies/{name}" for name in suite.strategies],
        "walk_forward_dir": "walk_forward" if suite.walk_forward else None,
    }
    _write_json(output_dir / "manifest.json", manifest)

    _write_run_result(output_dir / "portfolio", suite.portfolio)

    strategies_root = output_dir / "strategies"
    for strategy_name, result in suite.strategies.items():
        _write_run_result(strategies_root / strategy_name, result)

    if suite.walk_forward:
        walk_forward_root = output_dir / "walk_forward"
        walk_forward_root.mkdir(parents=True, exist_ok=True)
        _write_json(
            walk_forward_root / "summary.json",
            _serialize(
                [
                    {
                        "window_id": window.window_id,
                        "train_start": window.train_start,
                        "train_end": window.train_end,
                        "test_start": window.test_start,
                        "test_end": window.test_end,
                        "portfolio_metrics": window.portfolio.metrics,
                    }
                    for window in suite.walk_forward
                ]
            ),
        )
        for window in suite.walk_forward:
            window_dir = walk_forward_root / window.window_id
            _write_run_result(window_dir / "portfolio", window.portfolio)
            for strategy_name, result in window.strategies.items():
                _write_run_result(window_dir / "strategies" / strategy_name, result)

    return output_dir


def _write_run_result(directory: Path, result: BacktestRunResult) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    _write_json(directory / "summary.json", _serialize(result))
    _write_text(directory / "report.md", _markdown_summary(result))
    _write_csv(directory / "equity_curve.csv", result.equity_curve)
    _write_csv(directory / "executions.csv", result.executions)
    _write_csv(directory / "trades.csv", result.trades)
    _write_text(directory / "equity_curve.svg", _line_chart_svg(result.equity_curve, title="Equity Curve", field="equity", color="#0f766e"))
    _write_text(directory / "drawdown.svg", _line_chart_svg(result.equity_curve, title="Drawdown", field="drawdown", color="#b91c1c"))


def _markdown_summary(result: BacktestRunResult) -> str:
    metrics = result.metrics
    lines = [
        f"# {result.name}",
        "",
        f"- Strategies: {', '.join(result.strategies)}",
        f"- Start: {result.start_time.isoformat() if result.start_time else 'n/a'}",
        f"- End: {result.end_time.isoformat() if result.end_time else 'n/a'}",
        f"- Final equity: {metrics.final_equity}",
        f"- Net PnL: {metrics.net_pnl}",
        f"- Total return: {metrics.total_return:.4f}",
        f"- Sharpe: {metrics.sharpe:.4f}",
        f"- Sortino: {metrics.sortino:.4f}",
        f"- Calmar: {metrics.calmar:.4f}",
        f"- Max drawdown: {metrics.max_drawdown:.4f}",
        f"- Profit factor: {metrics.profit_factor:.4f}",
        f"- Expectancy: {metrics.expectancy}",
        f"- Turnover: {metrics.turnover:.4f}",
        f"- Average hold time (hours): {metrics.hold_time_hours:.4f}",
        "",
        "## Per Symbol",
        "",
        "| Symbol | Trades | Net PnL | Win Rate | Profit Factor | Expectancy |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for label, breakdown in sorted(metrics.per_symbol.items()):
        lines.append(_breakdown_row(label, breakdown))
    lines.extend(
        [
            "",
            "## Per Regime",
            "",
            "| Regime | Trades | Net PnL | Win Rate | Profit Factor | Expectancy |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for label, breakdown in sorted(metrics.per_regime.items()):
        lines.append(_breakdown_row(label, breakdown))
    return "\n".join(lines) + "\n"


def _breakdown_row(label: str, breakdown: BreakdownMetrics) -> str:
    return (
        f"| {label} | {breakdown.trades} | {breakdown.net_pnl} | "
        f"{breakdown.win_rate:.4f} | {breakdown.profit_factor:.4f} | {breakdown.expectancy} |"
    )


def _write_csv(path: Path, rows) -> None:
    rows = list(rows)
    fieldnames = list(_serialize(rows[0]).keys()) if rows else []
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        if fieldnames:
            writer.writeheader()
            for row in rows:
                writer.writerow(_serialize(row))


def _write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def _write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def _serialize(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if is_dataclass(value):
        return {key: _serialize(item) for key, item in asdict(value).items()}
    if isinstance(value, dict):
        return {str(key): _serialize(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_serialize(item) for item in value]
    return value


def _line_chart_svg(points: list[EquityPoint], *, title: str, field: str, color: str) -> str:
    width = 1000
    height = 320
    padding = 28
    if not points:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
            f'<text x="20" y="40">{title}: no data</text></svg>'
        )

    values = [float(getattr(point, field)) for point in points]
    minimum = min(values)
    maximum = max(values)
    if minimum == maximum:
        minimum -= 1.0
        maximum += 1.0

    def scale_x(index: int) -> float:
        if len(points) == 1:
            return padding
        return padding + ((width - (padding * 2)) * index / (len(points) - 1))

    def scale_y(value: float) -> float:
        return height - padding - (((value - minimum) / (maximum - minimum)) * (height - (padding * 2)))

    path_data = " ".join(
        (
            f"{'M' if index == 0 else 'L'} {scale_x(index):.2f} {scale_y(value):.2f}"
            for index, value in enumerate(values)
        )
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'<rect width="{width}" height="{height}" fill="#ffffff" />'
        f'<text x="{padding}" y="20" font-size="16" fill="#111827">{title}</text>'
        f'<line x1="{padding}" y1="{height - padding}" x2="{width - padding}" y2="{height - padding}" stroke="#d1d5db" />'
        f'<line x1="{padding}" y1="{padding}" x2="{padding}" y2="{height - padding}" stroke="#d1d5db" />'
        f'<path d="{path_data}" fill="none" stroke="{color}" stroke-width="2" />'
        f'<text x="{padding}" y="{height - 8}" font-size="12" fill="#6b7280">{points[0].timestamp.isoformat()}</text>'
        f'<text x="{width - padding - 180}" y="{height - 8}" font-size="12" fill="#6b7280">{points[-1].timestamp.isoformat()}</text>'
        f'</svg>'
    )
