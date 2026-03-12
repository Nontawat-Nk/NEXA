from __future__ import annotations

from dashboard_app.renderers.common import flatten_reasons, summarize_signal_rows


def render_opportunity_scanner(ui, client, *, artifact_name: str) -> None:
    status = client.get_status()
    arbitrage = client.list_arbitrage()
    signals = client.list_signals(limit=30)
    predictions = client.list_predictions(artifact_name=artifact_name, limit=30) if artifact_name else []

    ui.configure_page("Opportunity Scanner")
    ui.render_mode_banner(status)
    ui.table_or_empty(
        "Ranked Arbitrage Opportunities",
        arbitrage,
        empty_message="No arbitrage opportunities available.",
    )
    for row in arbitrage:
        with ui.expander(f"Arbitrage {row['key']}"):
            ui.table_or_empty("Opportunity Reasons", flatten_reasons(row.get("reasons", [])), empty_message="No arbitrage reasons.")
            ui.table_or_empty("Opportunity Legs", row.get("legs", []), empty_message="No legs available.")

    ui.table_or_empty("Latest Strategy Setups", summarize_signal_rows(signals), empty_message="No strategy setups available.")
    for row in signals:
        with ui.expander(f"Signal {row['strategy']} {row['symbol']}"):
            ui.table_or_empty("Signal Reasons", flatten_reasons(row.get("reasons", [])), empty_message="No structured signal reasons.")

    ui.table_or_empty(
        "ML Overlay Predictions",
        predictions,
        empty_message="No ML predictions available. Supply a trained artifact name to enable this section.",
    )
