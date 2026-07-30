"""Modelos preditivos locais com validação temporal, calibração e governança."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score, brier_score_loss, f1_score, precision_score,
    recall_score, roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

try:
    from .utils import PROCESSED, save_csv
except ImportError:
    from utils import PROCESSED, save_csv

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "data" / "models"
MODEL_VERSION = "2026.07.1"
TRAINED_AT = "2026-06-30T23:59:59Z"
FORBIDDEN_FEATURES = {
    "active_status", "churn_risk_score", "renewal_intent", "upsell_opportunity",
    "status", "lifecycle_stage", "churn_date", "churn_reason", "renewal_status",
    "renewal_probability", "renewed_value", "renewed_at", "non_renewal_reason",
    "realized_value", "expansion_status", "expansion_date",
}
NUMERIC_FEATURES = [
    "recurring_revenue", "onboarding_score", "days_to_first_login",
    "days_to_first_class", "classes_watched_7d", "app_sessions_7d",
    "community_interactions_7d",
]
CATEGORICAL_FEATURES = [
    "segment", "plan", "channel", "implementation_complexity", "payment_method",
]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def _read(name: str, dates: list[str] | None = None) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / f"{name}.csv", parse_dates=dates or [])


def build_snapshot_dataset() -> pd.DataFrame:
    """Cria uma fotografia aos 30 dias; nenhum campo realizado após o corte entra em X."""
    accounts = _read("customer_accounts", ["contract_start_date"])
    onboarding = _read("onboarding")
    activation = _read("student_activation")
    students = _read("students")[["student_id", "lead_id"]]
    enrollments = _read("enrollments")[["lead_id", "payment_method"]]
    activation = activation.rename(columns={"student_id": "customer_id"})
    frame = (accounts.merge(onboarding[["customer_id", "onboarding_score", "implementation_complexity"]], on="customer_id")
             .merge(activation[["customer_id", "days_to_first_login", "days_to_first_class",
                                "classes_watched_7d", "app_sessions_7d", "community_interactions_7d"]], on="customer_id")
             .merge(students.rename(columns={"student_id": "customer_id"}), on="customer_id")
             .merge(enrollments, on="lead_id"))
    frame["observation_date"] = frame["contract_start_date"] + pd.Timedelta(days=30)

    churn = _read("churn_events", ["churn_date"])[["customer_id", "churn_date"]]
    renewal = _read("renewals")[["customer_id", "renewal_status"]]
    expansion = _read("cs_expansions")[["customer_id", "expansion_status"]]
    refunds = (_read("refunds").merge(_read("orders")[["order_id", "customer_key"]], on="order_id")
               .groupby("customer_key").size().rename("refund_target"))
    frame = (frame.merge(churn, on="customer_id", how="left")
             .merge(renewal, on="customer_id", how="left")
             .merge(expansion, on="customer_id", how="left"))
    frame["churn_target"] = (
        frame["churn_date"].notna()
        & (frame["churn_date"] > frame["observation_date"])
        & (frame["churn_date"] <= frame["observation_date"] + pd.Timedelta(days=365))
    ).astype(int)
    frame["renewal_target"] = (frame["renewal_status"] == "renovado").astype(int)
    frame["renewal_eligible"] = frame["renewal_status"].isin(["renovado", "em risco"])
    frame["expansion_target"] = (frame["expansion_status"] == "ganha").astype(int)
    frame["refund_target"] = frame["lead_id"].map(refunds).fillna(0).gt(0).astype(int)
    return frame


def _temporal_split(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    ordered = frame.sort_values(["observation_date", "customer_id"]).reset_index(drop=True)
    dates = np.sort(ordered["observation_date"].unique())
    cut_train = dates[int(len(dates) * .60)]
    cut_validation = dates[int(len(dates) * .80)]
    return (
        ordered[ordered.observation_date <= cut_train],
        ordered[(ordered.observation_date > cut_train) & (ordered.observation_date <= cut_validation)],
        ordered[ordered.observation_date > cut_validation],
    )


def _preprocessor() -> ColumnTransformer:
    numeric = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([("num", numeric, NUMERIC_FEATURES), ("cat", categorical, CATEGORICAL_FEATURES)])


def _metric(y: pd.Series, score: np.ndarray, threshold: float) -> dict[str, float | int]:
    pred = score >= threshold
    return {
        "samples": int(len(y)), "prevalence": round(float(y.mean()), 6),
        "roc_auc": round(float(roc_auc_score(y, score)), 6) if y.nunique() > 1 else None,
        "pr_auc": round(float(average_precision_score(y, score)), 6),
        "precision": round(float(precision_score(y, pred, zero_division=0)), 6),
        "recall": round(float(recall_score(y, pred, zero_division=0)), 6),
        "f1": round(float(f1_score(y, pred, zero_division=0)), 6),
        "brier": round(float(brier_score_loss(y, score)), 6),
    }


def _calibrate(validation_score: np.ndarray, validation_y: pd.Series) -> LogisticRegression:
    clipped = np.clip(validation_score, 1e-6, 1 - 1e-6)
    logits = np.log(clipped / (1 - clipped)).reshape(-1, 1)
    return LogisticRegression(random_state=42, solver="liblinear").fit(logits, validation_y)


def _apply_calibrator(calibrator: LogisticRegression, score: np.ndarray) -> np.ndarray:
    clipped = np.clip(score, 1e-6, 1 - 1e-6)
    return calibrator.predict_proba(np.log(clipped / (1 - clipped)).reshape(-1, 1))[:, 1]


def train_models() -> dict:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    snapshot = build_snapshot_dataset()
    definitions = {
        "churn_365d": ("churn_target", snapshot),
        "renewal": ("renewal_target", snapshot[snapshot["renewal_eligible"]].copy()),
        "expansion": ("expansion_target", snapshot),
        "refund": ("refund_target", snapshot),
    }
    actions = {
        "churn_365d": "Priorizar outreach de retenção no top 10%, com holdout para medir impacto.",
        "renewal": "Priorizar playbook de renovação antes da janela contratual.",
        "expansion": "Ordenar revisão humana de oportunidades de expansão.",
        "refund": "Não operacionalizar; investigar novos sinais de pagamento e suporte.",
    }
    registry, score_rows, segment_rows, explanation_rows = [], [], [], []
    for model_name, (target, population) in definitions.items():
        train, validation, test = _temporal_split(population)
        if any(part[target].nunique() < 2 for part in (train, validation, test)):
            raise ValueError(f"{model_name}: corte temporal sem as duas classes")
        pipeline = Pipeline([
            ("preprocessor", _preprocessor()),
            ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced",
                                               random_state=42, solver="liblinear")),
        ])
        pipeline.fit(train[FEATURES], train[target])
        raw_validation = pipeline.predict_proba(validation[FEATURES])[:, 1]
        calibrator = _calibrate(raw_validation, validation[target])
        calibrated_validation = _apply_calibrator(calibrator, raw_validation)
        candidates = np.linspace(.05, .95, 181)
        threshold = float(max(candidates, key=lambda x: f1_score(validation[target], calibrated_validation >= x)))
        raw_test = pipeline.predict_proba(test[FEATURES])[:, 1]
        calibrated_test = _apply_calibrator(calibrator, raw_test)
        metrics = _metric(test[target], calibrated_test, threshold)
        baseline_score = np.repeat(float(train[target].mean()), len(test))
        baseline = _metric(test[target], baseline_score, .5)
        top_n = max(1, int(np.ceil(len(test) * .10)))
        lift = float(test[target].iloc[np.argsort(-calibrated_test)[:top_n]].mean() / max(test[target].mean(), 1e-9))

        transformed = pipeline.named_steps["preprocessor"].get_feature_names_out()
        coefficients = pipeline.named_steps["classifier"].coef_[0]
        for feature, coefficient in sorted(zip(transformed, coefficients), key=lambda x: abs(x[1]), reverse=True)[:15]:
            explanation_rows.append({"model_name": model_name, "feature": feature, "coefficient": round(float(coefficient), 6),
                                     "interpretation": "associação positiva" if coefficient > 0 else "associação negativa"})
        for segment, group in test.assign(model_score=calibrated_test).groupby("segment"):
            segment_metric = _metric(group[target], group["model_score"].to_numpy(), threshold)
            segment_rows.append({"model_name": model_name, "segment": segment, **segment_metric})
        for row, score in zip(test.itertuples(), calibrated_test):
            score_rows.append({
                "customer_id": row.customer_id, "model_name": model_name, "score": round(float(score), 6),
                "risk_band": "alto" if score >= threshold else ("médio" if score >= threshold * .6 else "baixo"),
                "threshold": round(threshold, 6), "observation_date": row.observation_date.date(),
                "dataset_split": "test", "tenant_id": row.tenant_id,
            })
        model_path = MODEL_DIR / f"{model_name}_{MODEL_VERSION}.joblib"
        joblib.dump({"pipeline": pipeline, "calibrator": calibrator, "features": FEATURES,
                     "threshold": threshold, "version": MODEL_VERSION}, model_path)
        validated = bool((metrics["roc_auc"] or 0) >= .55 and lift >= 1.10
                         and metrics["pr_auc"] > baseline["pr_auc"])
        registry.append({
            "model_name": model_name, "model_version": MODEL_VERSION,
            "status": "validated" if validated else "rejected_no_signal",
            "trained_at": TRAINED_AT, "algorithm": "logistic_regression_calibrated",
            "target": target, "observation_window": "primeiros 30 dias",
            "prediction_horizon": "365 dias" if model_name == "churn_365d" else "próximo evento contratual",
            "train_end": str(train.observation_date.max().date()),
            "validation_start": str(validation.observation_date.min().date()),
            "validation_end": str(validation.observation_date.max().date()),
            "test_start": str(test.observation_date.min().date()),
            "test_end": str(test.observation_date.max().date()),
            "threshold": round(threshold, 6), "test_metrics": metrics, "baseline_metrics": baseline,
            "lift_at_10pct": round(lift, 6), "features": FEATURES,
            "forbidden_features": sorted(FORBIDDEN_FEATURES),
            "artifact": str(model_path.relative_to(ROOT)).replace("\\", "/"),
            "artifact_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(),
            "operational_action": actions[model_name],
            "limitations": "Dados sintéticos; relações são preditivas/associativas e não demonstram causa raiz.",
        })
    save_csv(pd.DataFrame(score_rows), "ml_scores.csv")
    save_csv(pd.DataFrame(segment_rows), "ml_segment_metrics.csv")
    save_csv(pd.DataFrame(explanation_rows), "ml_explanations.csv")
    (MODEL_DIR / "model_registry.json").write_text(
        json.dumps({"generated_at": TRAINED_AT, "models": registry}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (PROCESSED / "model_registry.json").write_text(
        json.dumps({"generated_at": TRAINED_AT, "models": registry}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return {"models": registry}


if __name__ == "__main__":
    result = train_models()
    validated = sum(item["status"] == "validated" for item in result["models"])
    rejected = len(result["models"]) - validated
    print(f"ML concluído: {validated} modelos validados; {rejected} rejeitado(s).")
