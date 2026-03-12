from __future__ import annotations

import streamlit as st

from dashboard_app.api_client import DashboardApiClient
from dashboard_app.config import get_settings
from dashboard_app.renderers.model_metrics import render_model_metrics
from dashboard_app.ui import DashboardUI


def main() -> None:
    settings = get_settings()
    st.set_page_config(page_title=f"Model Metrics | {settings.dashboard_title}", layout="wide")
    artifact_name = st.text_input("ML Artifact Name", value=settings.dashboard_default_ml_artifact)
    render_model_metrics(DashboardUI(st, settings), DashboardApiClient(settings), artifact_name=artifact_name)


if __name__ == "__main__":
    main()
