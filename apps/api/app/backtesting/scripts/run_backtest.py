from __future__ import annotations

import argparse
import logging

from app.backtesting.config import build_simulation_parameters, load_backtest_config, resolve_output_dir
from app.backtesting.reporting import save_backtest_report
from app.backtesting.repository import BacktestRepository
from app.backtesting.walk_forward import run_backtest_suite
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import db_session_context


logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a no-lookahead-safe backtest from persisted feature and market data.")
    parser.add_argument("--config", required=True, help="Path to a TOML backtest config file.")
    parser.add_argument("--output-root", default=None, help="Optional output-root override.")
    return parser


def main() -> None:
    configure_logging()
    args = build_parser().parse_args()
    config, config_path = load_backtest_config(args.config)
    settings = get_settings()
    simulation = build_simulation_parameters(config, settings)
    output_dir = resolve_output_dir(config, config_path=config_path, output_root_override=args.output_root)

    with db_session_context() as session:
        repository = BacktestRepository(session)
        dataset = repository.load_dataset(
            symbols=config.symbols,
            interval=config.interval,
            start_time=config.start_time,
            end_time=config.end_time,
        )

    suite = run_backtest_suite(config=config, dataset=dataset, simulation=simulation)
    saved_dir = save_backtest_report(suite=suite, config=config, output_dir=output_dir)
    logger.info("backtest artifacts saved to %s", saved_dir)
    print(saved_dir)


if __name__ == "__main__":
    main()
