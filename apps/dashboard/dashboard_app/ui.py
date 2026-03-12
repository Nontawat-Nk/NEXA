from __future__ import annotations

from contextlib import contextmanager
from typing import Any

import pandas as pd

from dashboard_app.config import DashboardSettings


class DashboardUI:
    def __init__(self, st_module, settings: DashboardSettings) -> None:
        self.st = st_module
        self.settings = settings

    def configure_page(self, title: str) -> None:
        try:
            self.st.set_page_config(page_title=f"{title} | {self.settings.dashboard_title}", layout="wide")
        except Exception:
            pass
        self.st.title(title)
        self.st.caption(f"{self.settings.dashboard_title} | API: {self.settings.dashboard_api_base_url}")

    def render_mode_banner(self, status: dict[str, Any] | None) -> None:
        if not status:
            self.st.warning("Backend status is unavailable.")
            return
        mode = str(status.get("trading_mode", "unknown")).upper()
        environment = str(status.get("environment", "unknown")).upper()
        prefix = str(status.get("api_v1_prefix", "n/a"))
        self.st.info(f"Mode: {mode} | Environment: {environment} | API prefix: {prefix}")

    def metrics(self, items: list[tuple[str, Any]]) -> None:
        columns = self.st.columns(max(len(items), 1))
        for column, (label, value) in zip(columns, items):
            column.metric(label, value)

    def table_or_empty(self, title: str, rows: list[dict[str, Any]], *, empty_message: str) -> None:
        self.st.subheader(title)
        if not rows:
            self.st.info(empty_message)
            return
        self.st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    def json_or_empty(self, title: str, payload: Any, *, empty_message: str) -> None:
        self.st.subheader(title)
        if not payload:
            self.st.info(empty_message)
            return
        self.st.json(payload)

    def line_chart_or_empty(self, title: str, rows: list[dict[str, Any]], *, x: str, y: str, empty_message: str) -> None:
        self.st.subheader(title)
        if not rows:
            self.st.info(empty_message)
            return
        frame = pd.DataFrame(rows)
        self.st.line_chart(frame.set_index(x)[y])

    def bar_chart_or_empty(self, title: str, rows: list[dict[str, Any]], *, x: str, y: str, empty_message: str) -> None:
        self.st.subheader(title)
        if not rows:
            self.st.info(empty_message)
            return
        frame = pd.DataFrame(rows)
        self.st.bar_chart(frame.set_index(x)[y])

    @contextmanager
    def expander(self, label: str):
        with self.st.expander(label):
            yield
