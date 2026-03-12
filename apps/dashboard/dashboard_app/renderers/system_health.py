from __future__ import annotations


def render_system_health(ui, client) -> None:
    health = client.get_health()
    status = client.get_status()
    risk_events = client.list_risk_events(limit=50)
    journal = client.list_trade_journal(limit=50)

    ui.configure_page("System Health / Event Log")
    ui.render_mode_banner(status)

    if health:
        ui.metrics(
            [
                ("Service", health.get("service")),
                ("Health", health.get("status")),
                ("Version", health.get("version")),
                ("Timestamp", health.get("timestamp_utc")),
            ]
        )
    else:
        ui.table_or_empty("Health", [], empty_message="Health endpoint is unavailable.")

    ui.json_or_empty("Status Payload", status, empty_message="Status endpoint is unavailable.")
    ui.table_or_empty("Recent Risk Events", risk_events, empty_message="No recent risk events.")
    ui.table_or_empty("Recent Trade Events", journal, empty_message="No recent trade events.")
