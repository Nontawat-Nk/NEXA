from __future__ import annotations

from dashboard_app.renderers.common import flatten_reasons


def render_risk_console(ui, client, *, decision: str | None) -> None:
    status = client.get_status()
    events = client.list_risk_events(limit=200, decision=decision)

    ui.configure_page("Risk Console")
    ui.render_mode_banner(status)
    ui.table_or_empty("Risk Events", events, empty_message="No risk events available for the selected filter.")
    for row in events:
        with ui.expander(f"Risk event {row['signal_id']} {row['decision']}"):
            ui.table_or_empty("Risk Reasons", flatten_reasons(row.get("reasons", [])), empty_message="No structured risk reasons.")
            ui.json_or_empty("Metadata", row.get("metadata", {}), empty_message="No risk metadata.")
