import json

import pandas as pd

from src.ml_models import FEATURES, FORBIDDEN_FEATURES, build_snapshot_dataset, train_models
from src.semantic_service import models_view
from src.utils import PROCESSED


def test_feature_contract_blocks_post_outcome_leakage():
    assert not (set(FEATURES) & FORBIDDEN_FEATURES)
    snapshot = build_snapshot_dataset()
    assert set(FEATURES).issubset(snapshot.columns)
    assert (snapshot["observation_date"] == snapshot["contract_start_date"] + pd.Timedelta(days=30)).all()


def test_registry_has_temporal_holdout_baseline_calibration_and_lift():
    registry = train_models()["models"]
    assert {item["model_name"] for item in registry} == {"churn_365d", "renewal", "expansion", "refund"}
    for item in registry:
        assert item["train_end"] < item["validation_start"] < item["test_start"]
        assert item["algorithm"] == "logistic_regression_calibrated"
        assert item["test_metrics"]["pr_auc"] > item["baseline_metrics"]["pr_auc"]
        assert item["lift_at_10pct"] > 1
        assert 0 <= item["test_metrics"]["brier"] <= 1
        assert len(item["artifact_sha256"]) == 64
        assert item["operational_action"]
    status = {item["model_name"]: item["status"] for item in registry}
    assert status["refund"] == "rejected_no_signal"
    assert all(status[name] == "validated" for name in {"churn_365d", "renewal", "expansion"})


def test_scores_registry_segments_and_semantic_contract():
    scores = pd.read_csv(PROCESSED / "ml_scores.csv")
    assert scores.score.between(0, 1).all()
    assert set(scores.risk_band) <= {"baixo", "médio", "alto"}
    assert (scores.tenant_id == "lumina_br").all()
    assert pd.read_csv(PROCESSED / "ml_segment_metrics.csv").model_name.nunique() == 4
    assert json.loads((PROCESSED / "model_registry.json").read_text(encoding="utf-8"))["models"]
    assert len(models_view("churn_365d", 10)["scores"]) == 10
