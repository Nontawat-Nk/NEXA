from __future__ import annotations

import streamlit as st

from dashboard_app.api_client import DashboardApiClient
from dashboard_app.config import get_settings
from dashboard_app.renderers.market_regime import render_market_regime
from dashboard_app.ui import DashboardUI


def main() -> None:
    settings = get_settings()
    st.set_page_config(page_title=f"Market Regime Overview | {settings.dashboard_title}", layout="wide")
    symbol = st.text_input("Symbol", value=settings.dashboard_default_symbol)
    interval = st.text_input("Interval", value=settings.dashboard_default_interval)
    render_market_regime(DashboardUI(st, settings), DashboardApiClient(settings), symbol=symbol, interval=interval)


if __name__ == "__main__":
    main()
