from __future__ import annotations

import argparse

from app.core.config import get_settings
from app.db.session import db_session_context
from app.ml.config import load_ml_training_config
from app.ml.training import MlTrainingService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Train supervised ML overlay artifacts.")
    parser.add_argument("--config", required=True, help="Path to ML training TOML config.")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    config, _ = load_ml_training_config(args.config)
    settings = get_settings()
    with db_session_context() as session:
        service = MlTrainingService(session, settings)
        report, artifact_path = service.train_and_save(config)
    print(f"trained artifact={report.artifact_name} models={[model.model_name for model in report.models]} path={artifact_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
