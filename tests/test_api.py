import pytest

pytest.importorskip("fastapi", reason="FastAPI é dependência opcional no runtime mínimo local")
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)
TENANT_HEADER = {"x-tenant-id": "lumina_br"}


def test_health_and_guardrail():
    assert client.get("/health").json()["status"] == "ok"
    response = client.post("/ai/query", json={"question": "DROP TABLE customers"}, headers=TENANT_HEADER)
    assert response.status_code == 400


def test_scenario_is_explicit_about_assumptions():
    response = client.post("/scenario", json={"churn_reduction_pp": 2, "media_change_pct": 0}, headers=TENANT_HEADER)
    assert response.status_code == 200
    assert response.json()["assumptions"]
    assert response.json()["p10"] < response.json()["p90"]


def test_metrics_period_filter_is_applied():
    full = client.get("/metrics", headers=TENANT_HEADER).json()
    partial = client.get("/metrics?start_date=2024-07-01&end_date=2024-12-31", headers=TENANT_HEADER).json()
    assert 0 < partial["net_revenue"] < full["net_revenue"]


def test_tenant_isolation():
    assert client.get("/metrics").status_code == 403
    assert client.get("/metrics", headers={"x-tenant-id": "outro"}).status_code == 403
    assert client.get("/metrics", headers=TENANT_HEADER).status_code == 200
