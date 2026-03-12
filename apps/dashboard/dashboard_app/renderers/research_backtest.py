from __future__ import annotations


def render_research_backtest(ui, client, *, run_name: str | None) -> None:
    status = client.get_status()
    runs = client.list_backtest_runs()
    detail = client.get_backtest_run(run_name) if run_name else None

    ui.configure_page("Research / Backtest")
    ui.render_mode_banner(status)
    ui.table_or_empty("Available Backtest Runs", runs, empty_message="No backtest artifacts were found.")

    if not detail:
        ui.table_or_empty("Selected Backtest Run", [], empty_message="Select a run to inspect portfolio metrics and curves.")
        return

    portfolio = detail["portfolio"]
    metrics = portfolio["metrics"]
    ui.metrics(
        [
            ("Total Return", metrics.get("total_return")),
            ("Sharpe", metrics.get("sharpe")),
            ("Max Drawdown", metrics.get("max_drawdown")),
            ("Trades", metrics.get("trade_count")),
        ]
    )
    ui.line_chart_or_empty(
        "Equity Curve",
        portfolio.get("equity_curve", []),
        x="timestamp",
        y="equity",
        empty_message="No equity curve available.",
    )
    ui.line_chart_or_empty(
        "Drawdown Curve",
        portfolio.get("equity_curve", []),
        x="timestamp",
        y="drawdown",
        empty_message="No drawdown curve available.",
    )
    ui.table_or_empty("Portfolio Trades", portfolio.get("trades", []), empty_message="No portfolio trades available.")
    ui.table_or_empty("Walk-Forward Windows", detail.get("walk_forward", []), empty_message="No walk-forward windows were saved for this run.")
