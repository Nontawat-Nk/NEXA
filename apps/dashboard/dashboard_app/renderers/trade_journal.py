from __future__ import annotations


def render_trade_journal(ui, client) -> None:
    status = client.get_status()
    journal = client.list_trade_journal(limit=200)

    ui.configure_page("Trade Journal")
    ui.render_mode_banner(status)
    ui.table_or_empty("Trade Journal Entries", journal, empty_message="No trade journal entries available.")
    for row in journal:
        with ui.expander(f"{row['event_time']} {row['strategy']} {row['symbol']}"):
            ui.json_or_empty("Trade Metadata", row.get("metadata", {}), empty_message="No trade metadata.")
