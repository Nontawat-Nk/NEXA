from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import REPO_ROOT
from app.ml.models import GradientBoostingClassifier, LogisticRegressionClassifier, RandomForestClassifier
from app.ml.types import (
    ArtifactManifest,
    BinaryClassificationMetrics,
    FeatureImportance,
    PersistedModelArtifact,
    TrainedModelReport,
    TrainingBundle,
    WalkForwardMetrics,
)


MODEL_TYPES = {
    "logistic_regression": LogisticRegressionClassifier,
    "random_forest": RandomForestClassifier,
    "gradient_boosting": GradientBoostingClassifier,
}


class ArtifactStore:
    def __init__(self, *, artifact_root: str | Path) -> None:
        root = Path(artifact_root)
        self.artifact_root = root if root.is_absolute() else (REPO_ROOT / root).resolve()

    def save_bundle(self, bundle: TrainingBundle, *, output_dir: str | Path) -> Path:
        target_dir = Path(output_dir)
        if not target_dir.is_absolute():
            target_dir = (self.artifact_root / target_dir).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)
        models_dir = target_dir / "models"
        models_dir.mkdir(parents=True, exist_ok=True)

        manifest_payload = {
            "artifact_name": bundle.manifest.artifact_name,
            "run_name": bundle.manifest.run_name,
            "trained_at": bundle.manifest.trained_at.isoformat(),
            "default_model_name": bundle.manifest.default_model_name,
            "feature_names": bundle.manifest.feature_names,
            "label_horizon_bars": bundle.manifest.label_horizon_bars,
            "positive_return_threshold_bps": bundle.manifest.positive_return_threshold_bps,
            "models": [self._serialize_model_report(report) for report in bundle.manifest.models],
        }
        (target_dir / "manifest.json").write_text(json.dumps(manifest_payload, indent=2), encoding="utf-8")

        for model in bundle.models:
            payload = {
                "artifact_name": model.artifact_name,
                "run_name": model.run_name,
                "trained_at": model.trained_at.isoformat(),
                "model_name": model.model_name,
                "model_kind": model.model_kind,
                "threshold": model.threshold,
                "feature_names": model.feature_names,
                "label_horizon_bars": model.label_horizon_bars,
                "positive_return_threshold_bps": model.positive_return_threshold_bps,
                "training_feature_means": model.training_feature_means,
                "training_feature_stds": model.training_feature_stds,
                "train_metrics": self._serialize_metrics(model.train_metrics),
                "validation_metrics": self._serialize_metrics(model.validation_metrics),
                "test_metrics": self._serialize_metrics(model.test_metrics),
                "walk_forward": [self._serialize_walk_forward(item) for item in model.walk_forward],
                "feature_importances": [asdict(item) for item in model.feature_importances],
                "model_state": model.model_state,
            }
            (models_dir / f"{model.model_name}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return target_dir

    def load_manifest(self, artifact_name: str) -> ArtifactManifest:
        artifact_dir = self.resolve_artifact_dir(artifact_name)
        payload = json.loads((artifact_dir / "manifest.json").read_text(encoding="utf-8"))
        return ArtifactManifest(
            artifact_name=payload["artifact_name"],
            run_name=payload["run_name"],
            trained_at=_parse_datetime(payload["trained_at"]),
            default_model_name=payload["default_model_name"],
            feature_names=list(payload["feature_names"]),
            label_horizon_bars=int(payload["label_horizon_bars"]),
            positive_return_threshold_bps=float(payload["positive_return_threshold_bps"]),
            models=[self._deserialize_model_report(item) for item in payload["models"]],
        )

    def load_model_artifact(self, artifact_name: str, model_name: str) -> PersistedModelArtifact:
        artifact_dir = self.resolve_artifact_dir(artifact_name)
        payload = json.loads((artifact_dir / "models" / f"{model_name}.json").read_text(encoding="utf-8"))
        return PersistedModelArtifact(
            artifact_name=payload["artifact_name"],
            run_name=payload["run_name"],
            trained_at=_parse_datetime(payload["trained_at"]),
            model_name=payload["model_name"],
            model_kind=payload["model_kind"],
            threshold=float(payload["threshold"]),
            feature_names=list(payload["feature_names"]),
            label_horizon_bars=int(payload["label_horizon_bars"]),
            positive_return_threshold_bps=float(payload["positive_return_threshold_bps"]),
            training_feature_means={key: float(value) for key, value in payload["training_feature_means"].items()},
            training_feature_stds={key: float(value) for key, value in payload["training_feature_stds"].items()},
            train_metrics=self._deserialize_metrics(payload["train_metrics"]),
            validation_metrics=self._deserialize_metrics(payload["validation_metrics"]),
            test_metrics=self._deserialize_metrics(payload["test_metrics"]),
            walk_forward=[self._deserialize_walk_forward(item) for item in payload["walk_forward"]],
            feature_importances=[FeatureImportance(name=item["name"], importance=float(item["importance"])) for item in payload["feature_importances"]],
            model_state=dict(payload["model_state"]),
        )

    def load_model(self, artifact_name: str, model_name: str):
        artifact = self.load_model_artifact(artifact_name, model_name)
        model_class = MODEL_TYPES[artifact.model_kind]
        return model_class.from_state(model_name=artifact.model_name, state=artifact.model_state)

    def resolve_artifact_dir(self, artifact_name: str) -> Path:
        candidate = (self.artifact_root / artifact_name).resolve()
        if self.artifact_root not in candidate.parents and candidate != self.artifact_root:
            raise FileNotFoundError(f"artifact path is outside root: {artifact_name}")
        if not candidate.exists():
            raise FileNotFoundError(f"artifact not found: {artifact_name}")
        return candidate

    def _serialize_metrics(self, metrics: BinaryClassificationMetrics) -> dict[str, object]:
        return asdict(metrics)

    def _deserialize_metrics(self, payload: dict[str, object]) -> BinaryClassificationMetrics:
        return BinaryClassificationMetrics(
            samples=int(payload["samples"]),
            positives=int(payload["positives"]),
            positive_rate=float(payload["positive_rate"]),
            accuracy=float(payload["accuracy"]),
            precision=float(payload["precision"]),
            recall=float(payload["recall"]),
            f1=float(payload["f1"]),
            log_loss=float(payload["log_loss"]),
            brier_score=float(payload["brier_score"]),
            average_target_return_bps=float(payload["average_target_return_bps"]),
        )

    def _serialize_walk_forward(self, item: WalkForwardMetrics) -> dict[str, object]:
        return {
            "window_id": item.window_id,
            "train_start": item.train_start.isoformat(),
            "train_end": item.train_end.isoformat(),
            "test_start": item.test_start.isoformat(),
            "test_end": item.test_end.isoformat(),
            "metrics": self._serialize_metrics(item.metrics),
        }

    def _deserialize_walk_forward(self, payload: dict[str, object]) -> WalkForwardMetrics:
        return WalkForwardMetrics(
            window_id=str(payload["window_id"]),
            train_start=_parse_datetime(str(payload["train_start"])),
            train_end=_parse_datetime(str(payload["train_end"])),
            test_start=_parse_datetime(str(payload["test_start"])),
            test_end=_parse_datetime(str(payload["test_end"])),
            metrics=self._deserialize_metrics(dict(payload["metrics"])),
        )

    def _serialize_model_report(self, report: TrainedModelReport) -> dict[str, object]:
        return {
            "model_name": report.model_name,
            "threshold": report.threshold,
            "train_metrics": self._serialize_metrics(report.train_metrics),
            "validation_metrics": self._serialize_metrics(report.validation_metrics),
            "test_metrics": self._serialize_metrics(report.test_metrics),
            "walk_forward": [self._serialize_walk_forward(item) for item in report.walk_forward],
            "feature_importances": [asdict(item) for item in report.feature_importances],
        }

    def _deserialize_model_report(self, payload: dict[str, object]) -> TrainedModelReport:
        return TrainedModelReport(
            model_name=str(payload["model_name"]),
            threshold=float(payload["threshold"]),
            train_metrics=self._deserialize_metrics(dict(payload["train_metrics"])),
            validation_metrics=self._deserialize_metrics(dict(payload["validation_metrics"])),
            test_metrics=self._deserialize_metrics(dict(payload["test_metrics"])),
            walk_forward=[self._deserialize_walk_forward(item) for item in payload["walk_forward"]],
            feature_importances=[FeatureImportance(name=item["name"], importance=float(item["importance"])) for item in payload["feature_importances"]],
        )


def _parse_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.astimezone(timezone.utc) if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)
