from __future__ import annotations

from app.ml.math_utils import clamp, safe_log
from app.ml.types import BinaryClassificationMetrics


def evaluate_binary_classifier(
    *,
    labels: list[int],
    probabilities: list[float],
    target_returns_bps: list[float],
    threshold: float,
) -> BinaryClassificationMetrics:
    sample_count = len(labels)
    if sample_count == 0:
        return BinaryClassificationMetrics(
            samples=0,
            positives=0,
            positive_rate=0.0,
            accuracy=0.0,
            precision=0.0,
            recall=0.0,
            f1=0.0,
            log_loss=0.0,
            brier_score=0.0,
            average_target_return_bps=0.0,
        )

    clipped = [clamp(probability, 1e-9, 1.0 - 1e-9) for probability in probabilities]
    predictions = [1 if probability >= threshold else 0 for probability in clipped]
    tp = sum(1 for label, prediction in zip(labels, predictions) if label == 1 and prediction == 1)
    tn = sum(1 for label, prediction in zip(labels, predictions) if label == 0 and prediction == 0)
    fp = sum(1 for label, prediction in zip(labels, predictions) if label == 0 and prediction == 1)
    fn = sum(1 for label, prediction in zip(labels, predictions) if label == 1 and prediction == 0)

    accuracy = (tp + tn) / sample_count
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    log_loss = -sum(
        (label * safe_log(probability)) + ((1 - label) * safe_log(1.0 - probability))
        for label, probability in zip(labels, clipped)
    ) / sample_count
    brier = sum((probability - label) ** 2 for label, probability in zip(labels, clipped)) / sample_count
    average_return = sum(target_returns_bps) / sample_count if target_returns_bps else 0.0

    return BinaryClassificationMetrics(
        samples=sample_count,
        positives=sum(labels),
        positive_rate=(sum(labels) / sample_count),
        accuracy=accuracy,
        precision=precision,
        recall=recall,
        f1=f1,
        log_loss=log_loss,
        brier_score=brier,
        average_target_return_bps=average_return,
    )
