from __future__ import annotations


def render_portfolio_positions(ui, client) -> None:
    status = client.get_status()
    pnl = client.get_portfolio_pnl()
    positions = client.list_positions()

    ui.configure_page("Portfolio / Positions")
    ui.render_mode_banner(status)

    if pnl:
        ui.metrics(
            [
                ("Equity", pnl.get("equity")),
                ("Net PnL", pnl.get("net_pnl")),
                ("Realized", pnl.get("realized_pnl")),
                ("Unrealized", pnl.get("unrealized_pnl")),
            ]
        )
    else:
        ui.table_or_empty("Portfolio PnL", [], empty_message="No portfolio summary available.")

    ui.table_or_empty("Open Positions", positions, empty_message="No positions are currently open.")
    ui.bar_chart_or_empty(
        "Net PnL by Symbol",
        [{"symbol": row["symbol"], "net_pnl": row["net_pnl"]} for row in positions],
        x="symbol",
        y="net_pnl",
        empty_message="No positions available for PnL charting.",
    )
