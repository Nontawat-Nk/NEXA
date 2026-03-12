from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from app.core.config import Settings
from app.ml.artifacts import ArtifactStore
from app.ml.inference import MlInferenceService
from app.ml.models.logistic_regression import LogisticRegressionClassifier
from app.ml.types import (
    ArtifactManifest,
    BinaryClassificationMetrics,
    FeatureImportance,
    PersistedModelArtifact,
    TrainedModelReport,
    TrainingBundle,
)


def make_metrics() -> BinaryClassificationMetrics:
    return BinaryClassificationMetrics(
        samples=4,
        positives=2,
        positive_rate=0.5,
        accuracy=0.75,
        precision=1.0,
        recall=0.5,
        f1=0.6666667,
        log_loss=0.5,
        brier_score=0.2,
        average_target_return_bps=12.0,
    )


def test_saved_artifacts_are_reloadable(tmp_path):
    model = LogisticRegressionClassifier(model_name="logistic_regression", learning_rate=0.1, epochs=50, l2_penalty=0.0)
    rows = [[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]]
    labels = [0, 0, 1, 1]
    model.fit(rows, labels)
    original = model.predict_probabilities(rows)
    metrics = make_metrics()
    importances = [FeatureImportance(name="f1", importance=1.0), FeatureImportance(name="f2", importance=0.5)]
    artifact = PersistedModelArtifact(
        artifact_name="unit-test-artifact",
        run_name="unit-test-artifact",
        trained_at=datetime(2026, 3, 13, 1, 0, tzinfo=timezone.utc),
        model_name="logistic_regression",
        model_kind="logistic_regression",
        threshold=0.55,
        feature_names=["f1", "f2"],
        label_horizon_bars=1,
        positive_return_threshold_bps=0.0,
        training_feature_means={"f1": 0.5, "f2": 0.5},
        training_feature_stds={"f1": 0.5, "f2": 0.5},
        train_metrics=metrics,
        validation_metrics=metrics,
        test_metrics=metrics,
        walk_forward=[],
        feature_importances=importances,
        model_state=model.to_state(),
    )
    bundle = TrainingBundle(
        manifest=ArtifactManifest(
            artifact_name="unit-test-artifact",
            run_name="unit-test-artifact",
            trained_at=datetime(2026, 3, 13, 1, 0, tzinfo=timezone.utc),
            default_model_name="logistic_regression",
            feature_names=["f1", "f2"],
            label_horizon_bars=1,
            positive_return_threshold_bps=0.0,
            models=[
                TrainedModelReport(
                    model_name="logistic_regression",
                    threshold=0.55,
                    train_metrics=metrics,
                    validation_metrics=metrics,
                    test_metrics=metrics,
                    walk_forward=[],
                    feature_importances=importances,
                )
            ],
        ),
        models=[artifact],
    )
    store = ArtifactStore(artifact_root=tmp_path)
    store.save_bundle(bundle, output_dir=tmp_path / "unit-test-artifact")

    reloaded = store.load_model("unit-test-artifact", "logistic_regression")
    restored = reloaded.predict_probabilities(rows)

    assert (tmp_path / "unit-test-artifact" / "manifest.json").exists()
    assert (tmp_path / "unit-test-artifact" / "models" / "logistic_regression.json").exists()
    assert restored == original


def test_inference_service_scores_latest_signals_from_point_in_time_data(tmp_path):
    metrics = make_metrics()
    model = LogisticRegressionClassifier(model_name="logistic_regression", learning_rate=0.1, epochs=50, l2_penalty=0.0)
    rows = [[1.0 for _ in range(31)], [0.0 for _ in range(31)]]
    labels = [1, 0]
    model.fit(rows, labels)
    feature_names = list(model.feature_statistics([f"f{i}" for i in range(31)])[0].keys())
    if not feature_names:
        feature_names = [f"f{i}" for i in range(31)]
    artifact_feature_names = [
        "strategy_spot_trend_rotation",
        "strategy_futures_momentum_orderflow",
        "market_type_spot",
        "market_type_futures",
        "direction_long",
        "direction_short",
        "regime_range",
        "regime_trend_up",
        "regime_overheated_uptrend",
        "regime_trend_down",
        "regime_high_vol_range",
        "regime_other",
        "signal_confidence",
        "signal_rr",
        "signal_notional_fraction",
        "signal_max_position_fraction",
        "signal_risk_fraction",
        "signal_stop_distance_bps",
        "signal_target_one_distance_bps",
        "signal_target_two_distance_bps",
        "cross_section_rank",
        "regime_confidence",
        "regime_trend_score",
        "regime_momentum_score",
        "regime_volatility_score",
        "regime_breadth_score",
        "regime_leverage_score",
        "regime_liquidity_score",
        "trend_sma_20_gap_bps",
        "trend_sma_50_gap_bps",
        "trend_ema_21_slope_bps",
        "momentum_return_1_bps",
        "momentum_return_5_bps",
        "momentum_return_20_bps",
        "momentum_rsi_14",
        "volatility_realized_20",
        "volatility_atr_14_bps",
        "volatility_range_20_bps",
        "micro_spread_bps",
        "micro_orderbook_imbalance_top5",
        "micro_trade_imbalance_50",
        "derivatives_funding_rate",
        "derivatives_open_interest_change_1_pct",
        "derivatives_open_interest_value",
        "flow_taker_buy_ratio_20",
    ]
    model.fit([[1.0 for _ in artifact_feature_names], [0.0 for _ in artifact_feature_names]], labels)
    importances = [FeatureImportance(name=artifact_feature_names[0], importance=1.0)]
    bundle = TrainingBundle(
        manifest=ArtifactManifest(
            artifact_name="prediction-artifact",
            run_name="prediction-artifact",
            trained_at=datetime(2026, 3, 13, 1, 0, tzinfo=timezone.utc),
            default_model_name="logistic_regression",
            feature_names=artifact_feature_names,
            label_horizon_bars=1,
            positive_return_threshold_bps=0.0,
            models=[
                TrainedModelReport(
                    model_name="logistic_regression",
                    threshold=0.55,
                    train_metrics=metrics,
                    validation_metrics=metrics,
                    test_metrics=metrics,
                    walk_forward=[],
                    feature_importances=importances,
                )
            ],
        ),
        models=[
            PersistedModelArtifact(
                artifact_name="prediction-artifact",
                run_name="prediction-artifact",
                trained_at=datetime(2026, 3, 13, 1, 0, tzinfo=timezone.utc),
                model_name="logistic_regression",
                model_kind="logistic_regression",
                threshold=0.55,
                feature_names=artifact_feature_names,
                label_horizon_bars=1,
                positive_return_threshold_bps=0.0,
                training_feature_means={name: 0.5 for name in artifact_feature_names},
                training_feature_stds={name: 0.5 for name in artifact_feature_names},
                train_metrics=metrics,
                validation_metrics=metrics,
                test_metrics=metrics,
                walk_forward=[],
                feature_importances=importances,
                model_state=model.to_state(),
            )
        ],
    )
    store = ArtifactStore(artifact_root=tmp_path)
    store.save_bundle(bundle, output_dir=tmp_path / "prediction-artifact")

    service = MlInferenceService(session=None, settings=Settings(ml_artifact_root=str(tmp_path)))
    service.artifact_store = store
    service.signal_repository = SimpleNamespace(
        list_latest_signals=lambda limit, strategy, symbol: [
            (
                SimpleNamespace(
                    id=1,
                    strategy="spot_trend_rotation",
                    market_type="spot",
                    interval="1m",
                    signal_version="v1",
                    as_of_time=datetime(2026, 3, 13, 0, 1, tzinfo=timezone.utc),
                    regime="trend_up",
                    direction="long",
                    confidence=Decimal("0.8"),
                    entry_price=Decimal("100"),
                    stop_price=Decimal("97"),
                    risk_reward_ratio=Decimal("2.0"),
                    reasons=[
                        {
                            "code": "trend_strength",
                            "message": "positive trend",
                            "metric": "trend_sma_20_gap_bps",
                            "value": 150.0,
                            "threshold": 40.0,
                            "comparison": ">=",
                        }
                    ],
                    targets=[{"label": "t1", "price": "105"}, {"label": "t2", "price": "108"}],
                    sizing_hint={
                        "notional_fraction": "0.08",
                        "max_position_fraction": "0.18",
                        "risk_fraction": "0.01",
                    },
                ),
                SimpleNamespace(id=1, symbol="BTCUSDT"),
            )
        ]
    )
    feature_row = SimpleNamespace(
        interval="1m",
        as_of_time=datetime(2026, 3, 13, 0, 1, tzinfo=timezone.utc),
        feature_version="v1",
        close_price=Decimal("100"),
        trend_sma_20_gap_bps=Decimal("150"),
        trend_sma_50_gap_bps=Decimal("140"),
        trend_ema_21_slope_bps=Decimal("10"),
        momentum_return_1_bps=Decimal("20"),
        momentum_return_5_bps=Decimal("90"),
        momentum_return_20_bps=Decimal("180"),
        momentum_rsi_14=Decimal("60"),
        volatility_realized_20=Decimal("0.02"),
        volatility_atr_14_bps=Decimal("120"),
        volatility_range_20_bps=Decimal("180"),
        micro_spread_bps=Decimal("2"),
        micro_orderbook_imbalance_top5=Decimal("0.1"),
        micro_trade_imbalance_50=Decimal("0.1"),
        derivatives_funding_rate=Decimal("0.0002"),
        derivatives_open_interest_change_1_pct=Decimal("1.0"),
        derivatives_open_interest_value=Decimal("1000000"),
        flow_taker_buy_ratio_20=Decimal("0.6"),
    )
    regime_row = SimpleNamespace(
        interval="1m",
        feature_version="v1",
        as_of_time=datetime(2026, 3, 13, 0, 1, tzinfo=timezone.utc),
        regime="trend_up",
        confidence=Decimal("0.8"),
        trend_score=Decimal("0.75"),
        momentum_score=Decimal("0.7"),
        volatility_score=Decimal("0.4"),
        breadth_score=Decimal("0.6"),
        leverage_score=Decimal("0.55"),
        liquidity_score=Decimal("0.7"),
    )
    service.feature_repository = SimpleNamespace(
        get_feature_snapshot_at_or_before=lambda symbol, interval, as_of_time: (feature_row, SimpleNamespace(id=1, symbol="BTCUSDT")),
        get_regime_state_at_or_before=lambda interval, as_of_time: regime_row,
        list_instruments=lambda: [(1, "BTCUSDT")],
    )

    predictions = service.score_latest_signals(
        artifact_name="prediction-artifact",
        model_name=None,
        limit=10,
        strategy=None,
        symbol=None,
    )

    assert len(predictions) == 1
    assert predictions[0].symbol == "BTCUSDT"
    assert 0.0 <= predictions[0].probability <= 1.0
