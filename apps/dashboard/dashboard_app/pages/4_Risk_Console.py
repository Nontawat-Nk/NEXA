from __future__ import annotations

import streamlit as st

from dashboard_app.api_client import DashboardApiClient
from dashboard_app.config import get_settings
from dashboard_app.renderers.risk_console import render_risk_console
from dashboard_app.ui import DashboardUI


def main() -> None:
    settings = get_settings()
    st.set_page_config(page_title=f"Risk Console | {settings.dashboard_title}", layout="wide")
    decision = st.selectbox("Decision Filter", options=["", "approved", "resized", "rejected"], index=0)
    render_risk_console(DashboardUI(st, settings), DashboardApiClient(settings), decision=decision or None)


if __name__ == "__main__":
    main()
