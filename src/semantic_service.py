"""Contratos semânticos compartilhados pela API e pela interface."""
from __future__ import annotations

from typing import Any
import json

import pandas as pd

try:
    from .utils import PROCESSED
except ImportError:
    from utils import PROCESSED


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / f"{name}.csv")


def acquisition_view(limit: int = 100) -> dict[str, Any]:
    spend = _read("daily_marketing_spend").groupby("channel", as_index=False).agg(
        spend=("spend", "sum"), impressions=("impressions", "sum"), clicks=("clicks", "sum"), leads=("leads", "sum"))
    enrollments = _read("enrollments")
    leads = _read("leads")[["lead_id", "channel"]]
    revenue = enrollments.merge(leads, on="lead_id", validate="many_to_one").groupby("channel", as_index=False).agg(
        buyers=("lead_id", "nunique"), commercial_net_revenue=("net_revenue", "sum"))
    result = spend.merge(revenue, on="channel", how="left").fillna(0)
    result["cac"] = result.spend / result.buyers.replace(0, pd.NA)
    result["roas"] = result.commercial_net_revenue / result.spend.replace(0, pd.NA)
    return {"grain": "uma linha por canal", "rows": result.sort_values("spend", ascending=False).head(limit).to_dict("records")}


def attribution_view(limit: int = 100) -> dict[str, Any]:
    frame = _read("revenue_attribution").groupby(["model", "channel"], as_index=False).attributed_revenue.sum()
    reconciliation = _read("attribution_reconciliation")
    return {"grain": "uma linha por modelo e canal", "rows": frame.head(limit).to_dict("records"),
            "reconciliation": reconciliation.to_dict("records"),
            "warning": "Atribuição distribui crédito; não prova incrementalidade."}


def funnel_view(limit: int = 100) -> dict[str, Any]:
    frame = _read("funnel_events")
    stages = ["lead_date", "mql_date", "sales_contact_date", "trial_class_date", "enrollment_date", "activation_date"]
    rows, previous = [], None
    for stage in stages:
        count = int(pd.to_datetime(frame[stage], errors="coerce").notna().sum())
        rows.append({"stage": stage, "entities": count, "conversion_from_previous": count / previous if previous else 1.0})
        previous = count
    return {"grain": "uma linha por etapa", "rows": rows[:limit]}


def lifecycle_view(limit: int = 100) -> dict[str, Any]:
    accounts = _read("customer_accounts")
    health = _read("health_score_history").sort_values("reference_date").groupby("customer_id").tail(1)
    distribution = accounts.groupby("lifecycle_stage", as_index=False).agg(accounts=("customer_id", "nunique"),
                                                                            mrr=("recurring_revenue", "sum"))
    risk = health.sort_values("overall_health_score").head(limit)
    return {"grain": "estágio e conta", "rows": distribution.to_dict("records"),
            "stage_distribution": distribution.to_dict("records"),
            "accounts_at_risk": risk.to_dict("records")}


def unit_economics_view(limit: int = 100) -> dict[str, Any]:
    economics = _read("customer_economics")
    summary = economics.groupby(["segment", "plan"], as_index=False).agg(
        customers=("customer_id", "nunique"), annual_revenue=("annual_revenue", "sum"),
        cost_to_serve=("cost_to_serve", "sum"), customer_contribution=("customer_contribution", "sum"))
    summary["contribution_rate"] = summary.customer_contribution / summary.annual_revenue.replace(0, pd.NA)
    return {"grain": "segmento e plano", "rows": summary.sort_values("customer_contribution", ascending=False).head(limit).to_dict("records")}


def capacity_view() -> dict[str, Any]:
    frame = _read("cs_capacity")
    return {"grain": "uma linha por CSM", "rows": frame.sort_values("utilization", ascending=False).to_dict("records"),
            "sustainable_utilization_limit": 0.80}


def experiments_view() -> dict[str, Any]:
    return {"grain": "uma linha por experimento", "rows": _read("experiment_results").to_dict("records")}


def data_quality_view() -> dict[str, Any]:
    return {"checks": _read("data_quality_report").to_dict("records"),
            "trust": _read("data_trust_history").tail(12).to_dict("records")}


def models_view(model_name: str | None = None, limit: int = 100) -> dict[str, Any]:
    registry = json.loads((PROCESSED / "model_registry.json").read_text(encoding="utf-8"))
    models = registry["models"]
    scores = _read("ml_scores")
    segments = _read("ml_segment_metrics")
    explanations = _read("ml_explanations")
    if model_name:
        if model_name not in {item["model_name"] for item in models}:
            raise ValueError("Modelo não encontrado")
        models = [item for item in models if item["model_name"] == model_name]
        scores = scores[scores.model_name == model_name]
        segments = segments[segments.model_name == model_name]
        explanations = explanations[explanations.model_name == model_name]
    return {
        "grain": "uma pontuação por cliente, modelo e data de observação",
        "models": models, "scores": scores.sort_values("score", ascending=False).head(limit).to_dict("records"),
        "segment_metrics": segments.to_dict("records"),
        "explanations": explanations.to_dict("records"),
        "warning": "Scores preditivos em dados sintéticos; associações não demonstram causa raiz.",
    }
