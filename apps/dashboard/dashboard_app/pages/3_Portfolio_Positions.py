from __future__ import annotations

import streamlit as st

from dashboard_app.api_client import DashboardApiClient
from dashboard_app.config import get_settings
from dashboard_app.renderers.portfolio_positions import render_portfolio_positions
from dashboard_app.ui import DashboardUI


def main() -> None:
    settings = get_settings()
    st.set_page_config(page_title=f"Portfolio / Positions | {settings.dashboard_title}", layout="wide")
    render_portfolio_positions(DashboardUI(st, settings), DashboardApiClient(settings))


if __name__ == "__main__":
    main()
