from __future__ import annotations

from contextlib import contextmanager

from dashboard_app.renderers.market_regime import render_market_regime
from dashboard_app.renderers.model_metrics import render_model_metrics
from dashboard_app.renderers.opportunity_scanner import render_opportunity_scanner
from dashboard_app.renderers.portfolio_positions import render_portfolio_positions
from dashboard_app.renderers.research_backtest import render_research_backtest
from dashboard_app.renderers.risk_console import render_risk_console
from dashboard_app.renderers.system_health import render_system_health
from dashboard_app.renderers.trade_journal import render_trade_journal


class FakeUI:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def configure_page(self, title: str) -> None:
        self.calls.append(f"configure:{title}")

    def render_mode_banner(self, status) -> None:
        self.calls.append("mode")

    def metrics(self, items) -> None:
        self.calls.append("metrics")

    def table_or_empty(self, title, rows, *, empty_message):
        self.calls.append(f"table:{title}")

    def json_or_empty(self, title, payload, *, empty_message):
        self.calls.append(f"json:{title}")

    def line_chart_or_empty(self, title, rows, *, x, y, empty_message):
        self.calls.append(f"line:{title}")

    def bar_chart_or_empty(self, title, rows, *, x, y, empty_message):
        self.calls.append(f"bar:{title}")

    @contextmanager
    def expander(self, label: str):
        self.calls.append(f"expander:{label}")
        yield


class EmptyClient:
    def get_status(self):
        return None

    def get_regime(self, interval):
        return None

    def get_feature(self, symbol, interval):
        return None

    def list_signals(self, **kwargs):
        return []

    def list_arbitrage(self):
        return []

    def list_predictions(self, **kwargs):
        return []

    def list_positions(self):
        return []

    def get_portfolio_pnl(self):
        return None

    def list_risk_events(self, **kwargs):
        return []

    def list_backtest_runs(self):
        return []

    def get_backtest_run(self, run_name):
        return None

    def list_trade_journal(self, **kwargs):
        return []

    def get_model_summary(self, artifact_name):
        return None

    def get_health(self):
        return None


def test_all_dashboard_renderers_handle_empty_states_without_crashing():
    ui = FakeUI()
    client = EmptyClient()

    render_market_regime(ui, client, symbol="BTCUSDT", interval="1m")
    render_opportunity_scanner(ui, client, artifact_name="")
    render_portfolio_positions(ui, client)
    render_risk_console(ui, client, decision=None)
    render_research_backtest(ui, client, run_name=None)
    render_trade_journal(ui, client)
    render_model_metrics(ui, client, artifact_name="")
    render_system_health(ui, client)

    assert any(call.startswith("configure:") for call in ui.calls)
