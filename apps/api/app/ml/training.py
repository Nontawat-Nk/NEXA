from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.backtesting.repository import BacktestRepository
from app.core.config import Settings
from app.ml.artifacts import ArtifactStore
from app.ml.config import MlTrainingConfig, build_simulation_parameters, resolve_ml_output_dir
from app.ml.dataset import build_training_dataset, split_dataset
from app.ml.evaluation import evaluate_binary_classifier
from app.ml.models import GradientBoostingClassifier, LogisticRegressionClassifier, RandomForestClassifier
from app.ml.types import (
    ArtifactManifest,
    PersistedModelArtifact,
    TrainingBundle,
    TrainingRunReport,
    TrainedModelReport,
    WalkForwardMetrics,
)


MODEL_BUILDERS = {
    "logistic_regression": lambda: LogisticRegressionClassifier(model_name="logistic_regression"),
    "random_forest": lambda: RandomForestClassifier(model_name="random_forest"),
    "gradient_boosting": lambda: GradientBoostingClassifier(model_name="gradient_boosting"),
}


class MlTrainingService:
    def __init__(self, session: Session, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.repository = BacktestRepository(session)
        self.artifact_store = ArtifactStore(artifact_root=settings.ml_artifact_root)

    def train_and_save(self, config: MlTrainingConfig) -> tuple[TrainingRunReport, str]:
        simulation = build_simulation_parameters(config, self.settings)
        historical_dataset = self.repository.load_dataset(
            symbols=config.symbols,
            interval=config.interval,
        )
        dataset = build_training_dataset(
            dataset=historical_dataset,
            strategies=config.strategies,
            label_horizon_bars=config.label_horizon_bars,
            positive_return_threshold_bps=config.positive_return_threshold_bps,
            simulation=simulation,
        )
        split = split_dataset(
            dataset,
            train_fraction=config.split.train_fraction,
            validation_fraction=config.split.validation_fraction,
            test_fraction=config.split.test_fraction,
        )

        trained_at = datetime.now(timezone.utc)
        model_reports: list[TrainedModelReport] = []
        artifacts: list[PersistedModelArtifact] = []

        for model_name in config.models:
            model = MODEL_BUILDERS[model_name]()
            model.fit(split.train.rows, split.train.labels)
            train_probabilities = model.predict_probabilities(split.train.rows)
            validation_probabilities = model.predict_probabilities(split.validation.rows)
            test_probabilities = model.predict_probabilities(split.test.rows)
            train_metrics = evaluate_binary_classifier(
                labels=split.train.labels,
                probabilities=train_probabilities,
                target_returns_bps=split.train.target_returns_bps,
                threshold=config.prediction_threshold,
            )
            validation_metrics = evaluate_binary_classifier(
                labels=split.validation.labels,
                probabilities=validation_probabilities,
                target_returns_bps=split.validation.target_returns_bps,
                threshold=config.prediction_threshold,
            )
            test_metrics = evaluate_binary_classifier(
                labels=split.test.labels,
                probabilities=test_probabilities,
                target_returns_bps=split.test.target_returns_bps,
                threshold=config.prediction_threshold,
            )
            walk_forward = build_walk_forward_metrics(
                config=config,
                model_name=model_name,
                full_dataset=dataset,
            )
            feature_importances = model.feature_importances(dataset.feature_names)[:20]
            report = TrainedModelReport(
                model_name=model_name,
                threshold=config.prediction_threshold,
                train_metrics=train_metrics,
                validation_metrics=validation_metrics,
                test_metrics=test_metrics,
                walk_forward=walk_forward,
                feature_importances=feature_importances,
            )
            means, stds = model.feature_statistics(dataset.feature_names)
            artifacts.append(
                PersistedModelArtifact(
                    artifact_name=config.run_name,
                    run_name=config.run_name,
                    trained_at=trained_at,
                    model_name=model_name,
                    model_kind=model.model_kind,
                    threshold=config.prediction_threshold,
                    feature_names=list(dataset.feature_names),
                    label_horizon_bars=config.label_horizon_bars,
                    positive_return_threshold_bps=config.positive_return_threshold_bps,
                    training_feature_means=means,
                    training_feature_stds=stds,
                    train_metrics=train_metrics,
                    validation_metrics=validation_metrics,
                    test_metrics=test_metrics,
                    walk_forward=walk_forward,
                    feature_importances=feature_importances,
                    model_state=model.to_state(),
                )
            )
            model_reports.append(report)

        default_model_name = select_default_model(model_reports)
        bundle = TrainingBundle(
            manifest=ArtifactManifest(
                artifact_name=config.run_name,
                run_name=config.run_name,
                trained_at=trained_at,
                default_model_name=default_model_name,
                feature_names=list(dataset.feature_names),
                label_horizon_bars=config.label_horizon_bars,
                positive_return_threshold_bps=config.positive_return_threshold_bps,
                models=model_reports,
            ),
            models=artifacts,
        )
        output_dir = resolve_ml_output_dir(config)
        saved_path = self.artifact_store.save_bundle(bundle, output_dir=output_dir)
        report = TrainingRunReport(
            run_name=config.run_name,
            artifact_name=config.run_name,
            trained_at=trained_at,
            feature_names=list(dataset.feature_names),
            label_horizon_bars=config.label_horizon_bars,
            positive_return_threshold_bps=config.positive_return_threshold_bps,
            models=model_reports,
        )
        return report, str(saved_path)


def build_walk_forward_metrics(
    *,
    config: MlTrainingConfig,
    model_name: str,
    full_dataset,
) -> list[WalkForwardMetrics]:
    walk_forward = config.walk_forward
    if not walk_forward.enabled:
        return []
    examples = full_dataset.examples
    if len(examples) < walk_forward.train_samples + walk_forward.test_samples:
        return []

    results: list[WalkForwardMetrics] = []
    step = walk_forward.step_samples or walk_forward.test_samples
    start = walk_forward.train_samples
    window_number = 1
    while start + walk_forward.test_samples <= len(examples):
        train_dataset = full_dataset.slice(start - walk_forward.train_samples, start)
        test_dataset = full_dataset.slice(start, start + walk_forward.test_samples)
        model = MODEL_BUILDERS[model_name]()
        model.fit(train_dataset.rows, train_dataset.labels)
        probabilities = model.predict_probabilities(test_dataset.rows)
        metrics = evaluate_binary_classifier(
            labels=test_dataset.labels,
            probabilities=probabilities,
            target_returns_bps=test_dataset.target_returns_bps,
            threshold=config.prediction_threshold,
        )
        results.append(
            WalkForwardMetrics(
                window_id=f"window-{window_number:03d}",
                train_start=train_dataset.examples[0].as_of_time,
                train_end=train_dataset.examples[-1].as_of_time,
                test_start=test_dataset.examples[0].as_of_time,
                test_end=test_dataset.examples[-1].as_of_time,
                metrics=metrics,
            )
        )
        window_number += 1
        start += step
    return results


def select_default_model(reports: list[TrainedModelReport]) -> str:
    ranked = sorted(
        reports,
        key=lambda item: (
            item.validation_metrics.log_loss,
            -item.validation_metrics.f1,
            -item.validation_metrics.average_target_return_bps,
        ),
    )
    return ranked[0].model_name
