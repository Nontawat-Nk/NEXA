from __future__ import annotations

import streamlit as st

from dashboard_app.api_client import DashboardApiClient
from dashboard_app.config import get_settings
from dashboard_app.ui import DashboardUI


def main() -> None:
    settings = get_settings()
    client = DashboardApiClient(settings)
    ui = DashboardUI(st, settings)
    status = client.get_status()
    health = client.get_health()

    ui.configure_page("NEXA Dashboard")
    ui.render_mode_banner(status)
    ui.metrics(
        [
            ("Trading Mode", status.get("trading_mode") if status else "unknown"),
            ("Environment", status.get("environment") if status else "unknown"),
            ("Docs Enabled", status.get("docs_enabled") if status else "unknown"),
            ("Health", health.get("status") if health else "unknown"),
        ]
    )
    st.markdown(
        "\n".join(
            [
                "Use the left sidebar to navigate the operational pages:",
                "- Market Regime Overview",
                "- Opportunity Scanner",
                "- Portfolio / Positions",
                "- Risk Console",
                "- Research / Backtest",
                "- Trade Journal",
                "- Model Metrics",
                "- System Health / Event Log",
            ]
        )
    )


if __name__ == "__main__":
    main()
