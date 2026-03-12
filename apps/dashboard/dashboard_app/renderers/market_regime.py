from __future__ import annotations

from dashboard_app.renderers.common import flatten_reasons, summarize_signal_rows


def render_market_regime(ui, client, *, symbol: str, interval: str) -> None:
    status = client.get_status()
    regime = client.get_regime(interval)
    feature = client.get_feature(symbol, interval)
    signals = client.list_signals(limit=20, symbol=symbol)

    ui.configure_page("Market Regime Overview")
    ui.render_mode_banner(status)

    if regime:
        ui.metrics(
            [
                ("Regime", regime.get("regime", "n/a")),
                ("Confidence", regime.get("confidence", "n/a")),
                ("Leader", regime.get("leader_symbol", "n/a")),
                ("Instruments", regime.get("instrument_count", "n/a")),
            ]
        )
    else:
        ui.table_or_empty("Latest Regime", [], empty_message="No regime state available.")

    if regime:
        ui.table_or_empty(
            "Regime Scores",
            [
                {"metric": "trend_score", "value": regime.get("trend_score")},
                {"metric": "momentum_score", "value": regime.get("momentum_score")},
                {"metric": "volatility_score", "value": regime.get("volatility_score")},
                {"metric": "breadth_score", "value": regime.get("breadth_score")},
                {"metric": "leverage_score", "value": regime.get("leverage_score")},
                {"metric": "liquidity_score", "value": regime.get("liquidity_score")},
            ],
            empty_message="No regime scores available.",
        )
        ui.table_or_empty(
            "Regime Reason Bundle",
            flatten_reasons(regime.get("reason_bundle", [])),
            empty_message="No regime reasons available.",
        )

    ui.table_or_empty(
        f"Latest Feature Snapshot: {symbol} {interval}",
        [feature] if feature else [],
        empty_message="No feature snapshot available for the selected symbol.",
    )
    ui.table_or_empty(
        f"Latest Signals: {symbol}",
        summarize_signal_rows(signals),
        empty_message="No signals available for the selected symbol.",
    )
    for row in signals:
        with ui.expander(f"{row['strategy']} {row['symbol']} reasoning"):
            ui.table_or_empty(
                "Signal Reasons",
                flatten_reasons(row.get("reasons", [])),
                empty_message="No structured signal reasons.",
            )
            ui.json_or_empty("Targets / Sizing", {"targets": row.get("targets", []), "sizing_hint": row.get("sizing_hint", {})}, empty_message="No target data.")
