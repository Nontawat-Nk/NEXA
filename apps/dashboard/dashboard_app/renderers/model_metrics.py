from __future__ import annotations


def render_model_metrics(ui, client, *, artifact_name: str) -> None:
    status = client.get_status()
    summary = client.get_model_summary(artifact_name)
    predictions = client.list_predictions(artifact_name=artifact_name, limit=30) if artifact_name else []

    ui.configure_page("Model Metrics")
    ui.render_mode_banner(status)

    if not artifact_name:
        ui.table_or_empty("Model Summary", [], empty_message="Supply an ML artifact name to inspect model metrics.")
        return

    if summary:
        ui.metrics(
            [
                ("Model", summary.get("model_name")),
                ("Threshold", summary.get("threshold")),
                ("Train Accuracy", summary.get("train_metrics", {}).get("accuracy")),
                ("Test Accuracy", summary.get("test_metrics", {}).get("accuracy")),
            ]
        )
        ui.table_or_empty(
            "Feature Importance",
            summary.get("feature_importances", []),
            empty_message="No feature importance data available.",
        )
        ui.bar_chart_or_empty(
            "Top Feature Importance",
            summary.get("feature_importances", []),
            x="name",
            y="importance",
            empty_message="No feature importance chart available.",
        )
        ui.table_or_empty(
            "Walk-Forward Metrics",
            summary.get("walk_forward", []),
            empty_message="No walk-forward metrics available.",
        )
    else:
        ui.table_or_empty("Model Summary", [], empty_message="No model summary found for the selected artifact.")

    ui.table_or_empty("Latest Predictions", predictions, empty_message="No prediction rows available for the selected artifact.")
