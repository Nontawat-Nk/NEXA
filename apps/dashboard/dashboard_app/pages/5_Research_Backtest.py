from __future__ import annotations

import streamlit as st

from dashboard_app.api_client import DashboardApiClient
from dashboard_app.config import get_settings
from dashboard_app.renderers.research_backtest import render_research_backtest
from dashboard_app.ui import DashboardUI


def main() -> None:
    settings = get_settings()
    st.set_page_config(page_title=f"Research / Backtest | {settings.dashboard_title}", layout="wide")
    run_name = st.text_input("Backtest Run Name", value="")
    render_research_backtest(DashboardUI(st, settings), DashboardApiClient(settings), run_name=run_name or None)


if __name__ == "__main__":
    main()
