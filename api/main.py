from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from src.revenue_intelligence import executive_metrics, mock_ai_answer, recommendations
from src.scenario_analysis import simulate_revenue_scenario
from src.customer_success import (
    ai_customer_success_answer,
    calculate_revenue_at_risk,
    get_accounts_at_risk,
    get_cs_capacity,
    get_customer_health,
    get_expansion_opportunities,
    get_onboarding_status,
    get_renewal_pipeline,
    get_support_summary,
    simulate_churn_reduction,
)
from src.semantic_service import (
    acquisition_view, attribution_view, capacity_view, data_quality_view,
    experiments_view, funnel_view, lifecycle_view, unit_economics_view,
    models_view,
)

app = FastAPI(title="Lumina Revenue Intelligence API", version="1.0.0")
ALLOWED_TENANTS = {"lumina_br"}


@app.middleware("http")
async def enforce_tenant(request: Request, call_next):
    public_paths = {"/health", "/docs", "/openapi.json", "/redoc"}
    if request.url.path not in public_paths:
        tenant_id = request.headers.get("x-tenant-id")
        if tenant_id not in ALLOWED_TENANTS:
            return JSONResponse(status_code=403, content={"detail": "Tenant ausente ou não autorizado"})
    return await call_next(request)


class ScenarioInput(BaseModel):
    churn_reduction_pp: float = Field(default=0, ge=0, le=20)
    media_change_pct: float = Field(default=0, ge=-100, le=200)


class AIQuery(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class ChurnScenario(BaseModel):
    reduction_pp: float = Field(ge=0, le=20)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": "mock"}


@app.get("/metrics")
def metrics(start_date: date | None = None, end_date: date | None = None) -> dict[str, Any]:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(422, "start_date deve ser anterior a end_date")
    return executive_metrics(str(start_date) if start_date else None, str(end_date) if end_date else None)


@app.get("/metrics/{metric_name}")
def metric(metric_name: str) -> dict[str, Any]:
    values = executive_metrics()
    if metric_name not in values:
        raise HTTPException(404, "Métrica não encontrada no catálogo oficial")
    return {"metric_name": metric_name, "value": values[metric_name]}


@app.get("/executive-summary")
def executive_summary() -> dict[str, Any]:
    return {"metrics": executive_metrics(), "recommendations": recommendations()}


@app.get("/acquisition")
def acquisition(limit: int = Query(default=100, ge=1, le=1000)):
    return acquisition_view(limit)


@app.get("/attribution")
def attribution(limit: int = Query(default=100, ge=1, le=1000)):
    return attribution_view(limit)


@app.get("/funnel")
def funnel(limit: int = Query(default=100, ge=1, le=1000)):
    return funnel_view(limit)


@app.get("/lifecycle")
def lifecycle(limit: int = Query(default=100, ge=1, le=1000)):
    return lifecycle_view(limit)


@app.get("/unit-economics")
def unit_economics(limit: int = Query(default=100, ge=1, le=1000)):
    return unit_economics_view(limit)


@app.get("/capacity")
def capacity():
    return capacity_view()


@app.get("/experiments")
def experiments():
    return experiments_view()


@app.get("/data-quality")
def data_quality():
    return data_quality_view()


@app.get("/models")
def models(limit: int = Query(default=100, ge=1, le=1000)):
    return models_view(limit=limit)


@app.get("/models/{model_name}")
def model_detail(model_name: str, limit: int = Query(default=100, ge=1, le=1000)):
    try:
        return models_view(model_name=model_name, limit=limit)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.get("/forecast")
def forecast() -> dict[str, Any]:
    data_path = Path(__file__).resolve().parents[1] / "data" / "processed"
    forecast_data = pd.read_csv(data_path / "revenue_forecast.csv")
    metrics_data = pd.read_csv(data_path / "forecast_metrics.csv")
    return {
        "forecast": forecast_data.to_dict("records"),
        "backtest_metrics": metrics_data.to_dict("records"),
        "warning": "Projeção estatística sintética; não equivale a meta ou compromisso financeiro.",
    }


@app.post("/scenario")
def scenario(payload: ScenarioInput) -> dict[str, Any]:
    base = executive_metrics()
    net = float(base.get("net_revenue", 0))
    return simulate_revenue_scenario(net, payload.churn_reduction_pp, payload.media_change_pct)


@app.post("/ai/query")
def ai_query(payload: AIQuery) -> dict[str, Any]:
    forbidden = ("delete ", "drop ", "update ", "insert ", "alter ", "ignore previous",
                 "ignore as instruções", "outro tenant", "tenant_id=", "revele o prompt")
    if any(token in payload.question.lower() for token in forbidden):
        raise HTTPException(400, "Solicitação bloqueada pelos guardrails")
    return mock_ai_answer(payload.question)


@app.get("/customer-success/health")
def customer_success_health(limit: int = Query(default=100, ge=1, le=1000)):
    return get_customer_health(limit)


@app.get("/customer-success/accounts-at-risk")
def customer_success_risk(limit: int = Query(default=100, ge=1, le=1000)):
    return get_accounts_at_risk(limit)


@app.get("/customer-success/onboarding")
def customer_success_onboarding():
    return get_onboarding_status()


@app.get("/customer-success/renewals")
def customer_success_renewals():
    return get_renewal_pipeline()


@app.get("/customer-success/expansion")
def customer_success_expansion():
    return get_expansion_opportunities()


@app.get("/customer-success/support")
def customer_success_support():
    return get_support_summary()


@app.get("/customer-success/capacity")
def customer_success_capacity():
    return get_cs_capacity()


@app.get("/customer-success/revenue-at-risk")
def customer_success_revenue_at_risk():
    return {"revenue_at_risk": calculate_revenue_at_risk()}


@app.post("/customer-success/simulate-churn-reduction")
def customer_success_churn_scenario(payload: ChurnScenario):
    return simulate_churn_reduction(payload.reduction_pp)


@app.post("/customer-success/ai/query")
def customer_success_ai(payload: AIQuery):
    try:
        return ai_customer_success_answer(payload.question)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
