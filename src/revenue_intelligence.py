"""Camada semântica determinística do Revenue Intelligence OS."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def safe_div(numerator: float, denominator: float) -> float:
    return float(numerator / denominator) if denominator else 0.0


def contribution_margin(net_revenue: float, variable_cost: float) -> float:
    return float(net_revenue - variable_cost)


def cac(marketing_spend: float, new_customers: int) -> float:
    return safe_div(marketing_spend, new_customers)


def ltv_cac(ltv: float, customer_acquisition_cost: float) -> float:
    return safe_div(ltv, customer_acquisition_cost)


def nrr(opening_mrr: float, expansion: float, contraction: float, churn: float) -> float:
    return safe_div(opening_mrr + expansion - contraction - churn, opening_mrr)


def grr(opening_mrr: float, contraction: float, churn: float) -> float:
    return safe_div(opening_mrr - contraction - churn, opening_mrr)


def payback_months(customer_acquisition_cost: float, monthly_contribution: float) -> float:
    return safe_div(customer_acquisition_cost, monthly_contribution)


def _read(name: str) -> pd.DataFrame:
    path = PROCESSED / name
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def executive_metrics(start_date: str | None = None, end_date: str | None = None) -> dict[str, Any]:
    enrollments = _read("enrollments.csv")
    ledger = _read("financial_ledger.csv")
    spend = _read("daily_marketing_spend.csv")
    students = _read("students.csv")
    if start_date or end_date:
        start = pd.Timestamp(start_date) if start_date else pd.Timestamp.min
        end = pd.Timestamp(end_date) if end_date else pd.Timestamp.max
        def within(frame: pd.DataFrame, column: str) -> pd.DataFrame:
            dates = pd.to_datetime(frame[column], errors="coerce")
            return frame[dates.between(start, end)].copy()
        enrollments = within(enrollments, "enrollment_date")
        ledger = within(ledger, "recognition_date")
        spend = within(spend, "date")
        students = within(students, "enrollment_date")
    if enrollments.empty:
        return {"status": "sem_dados", "tenant_id": "lumina_br"}
    if not ledger.empty:
        gross = float(ledger["gross_revenue"].sum())
        net = float(ledger["recognized_net_revenue"].sum())
        margin = float(ledger["contribution_margin"].sum())
    else:
        gross = float(enrollments.get("ticket_value", pd.Series(dtype=float)).sum())
        net = float(enrollments.get("net_revenue", pd.Series(dtype=float)).sum())
        margin = contribution_margin(net, net * 0.31)
    investment = float(spend.get("spend", pd.Series(dtype=float)).sum())
    buyers = int(enrollments["lead_id"].nunique()) if "lead_id" in enrollments else len(enrollments)
    avg_ticket = safe_div(net, len(enrollments))
    return {
        "status": "ok",
        "tenant_id": "lumina_br",
        "gross_revenue": round(gross, 2),
        "net_revenue": round(net, 2),
        "contribution_margin": round(margin, 2),
        "marketing_spend": round(investment, 2),
        "customers": int(students["student_id"].nunique()) if "student_id" in students else buyers,
        "orders": int(len(enrollments)),
        "average_ticket": round(avg_ticket, 2),
        "blended_cac": round(cac(investment, buyers), 2),
        "assumptions": ["ledger financeiro sintético reconciliado"] if not ledger.empty else ["custo variável estimado"],
    }


@dataclass(frozen=True)
class Recommendation:
    title: str
    problem: str
    evidence: str
    estimated_financial_impact: float
    confidence: str
    effort: str
    risk: str
    priority: float
    action: str
    owner: str
    deadline: str
    tracking_metric: str
    validation_method: str


def recommendations() -> list[dict[str, Any]]:
    metrics = executive_metrics()
    if metrics.get("status") != "ok":
        return []
    impact = round(metrics["marketing_spend"] * 0.05, 2)
    item = Recommendation(
        title="Teste controlado de realocação de mídia",
        problem="O investimento deve ser avaliado por margem incremental, não apenas por receita bruta.",
        evidence=f"Investimento observado de R$ {metrics['marketing_spend']:,.2f}; CAC blended de R$ {metrics['blended_cac']:,.2f}.",
        estimated_financial_impact=impact,
        confidence="média",
        effort="médio",
        risk="A realocação pode reduzir volume no curto prazo.",
        priority=2.5,
        action="Realocar 10% do orçamento apenas em holdout por quatro semanas.",
        owner="Growth + RevOps",
        deadline="30 dias",
        tracking_metric="margem de contribuição incremental",
        validation_method="Teste geográfico ou holdout com pré-registro.",
    )
    return [asdict(item)]


def mock_ai_answer(question: str) -> dict[str, Any]:
    metrics = executive_metrics()
    return {
        "interpreted_question": question.strip(),
        "period": "últimos 24 meses disponíveis",
        "filters": {"tenant_id": "lumina_br"},
        "sources": ["enrollments.csv", "daily_marketing_spend.csv", "students.csv"],
        "metrics": ["receita líquida", "margem de contribuição", "CAC blended"],
        "definitions": "Métricas calculadas pela camada semântica versionada.",
        "result": metrics,
        "evidence": recommendations(),
        "limitations": ["Dados sintéticos", "Associações não demonstram causalidade",
                        "Modelos preditivos não possuem validade externa"],
        "confidence": "média",
        "recommendation": "Validar decisões com experimento controlado e monitoramento de margem.",
        "next_steps": ["Revisar cobertura de identidade", "Executar holdout de mídia"],
        "validation": "Pré-registrar hipótese, métrica primária e janela de decisão.",
    }
