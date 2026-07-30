"""Customer Success e Pós-Venda Intelligence determinístico e auditável."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

try:
    from .utils import PROCESSED, save_csv
except ImportError:
    from utils import PROCESSED, save_csv

RANDOM_SEED = 42
REFERENCE_DATE = pd.Timestamp("2026-06-30")
HEALTH_WEIGHTS = {
    "adoption_score": 0.20, "engagement_score": 0.15, "onboarding_score": 0.15,
    "support_score": 0.15, "satisfaction_score": 0.10, "payment_score": 0.10,
    "relationship_score": 0.10, "outcome_score": 0.05,
}
HEALTH_THRESHOLDS = {"healthy": 80, "attention": 60, "risk": 40}
ADOPTION_WEIGHTS = {"recency": 0.30, "frequency": 0.25, "depth": 0.25, "breadth": 0.20}


def safe_div(numerator: float, denominator: float) -> float:
    return float(numerator / denominator) if denominator else 0.0


def health_category(score: float) -> str:
    if score >= HEALTH_THRESHOLDS["healthy"]:
        return "saudável"
    if score >= HEALTH_THRESHOLDS["attention"]:
        return "atenção"
    if score >= HEALTH_THRESHOLDS["risk"]:
        return "risco"
    return "risco crítico"


def adoption_score(recency: float, frequency: float, depth: float, breadth: float) -> float:
    values = {"recency": recency, "frequency": frequency, "depth": depth, "breadth": breadth}
    return round(sum(float(values[key]) * weight for key, weight in ADOPTION_WEIGHTS.items()), 2)


def overall_health_score(**components: float) -> float:
    missing = set(HEALTH_WEIGHTS) - set(components)
    if missing:
        raise ValueError(f"Componentes ausentes: {sorted(missing)}")
    return round(sum(float(components[name]) * weight for name, weight in HEALTH_WEIGHTS.items()), 2)


def derive_lifecycle_stage(onboarding_status: str, activated: bool, adoption: float, health: float,
                           days_to_renewal: int, renewed: bool, expanded: bool,
                           reactivated: bool, churned: bool) -> str:
    if churned:
        return "Churn"
    if reactivated:
        return "Reativado"
    if expanded:
        return "Expandido"
    if renewed:
        return "Renovado"
    if 0 <= days_to_renewal <= 90:
        return "Renovação próxima"
    if health < 60:
        return "Em risco"
    if health >= 80 and adoption >= 65:
        return "Saudável"
    if activated and adoption >= 40:
        return "Em adoção"
    if activated:
        return "Ativado"
    if onboarding_status in {"iniciado", "atrasado"}:
        return "Em onboarding"
    return "Novo cliente"


def renewal_probability(health: float, adoption: float, relationship: float, payment: float, nps: float) -> float:
    score = 0.30 * health + 0.25 * adoption + 0.15 * relationship + 0.15 * payment + 0.15 * nps
    return round(float(np.clip(score / 100, 0.05, 0.98)), 4)


def expansion_propensity(usage: float, plan_limit: float, satisfaction: float, growth: float, health: float) -> float:
    if health < 40:
        return 0.0
    score = 0.25 * usage + 0.25 * plan_limit + 0.15 * satisfaction + 0.15 * growth + 0.20 * health
    return round(float(np.clip(score, 0, 100)), 2)


def classify_support_text(text: str) -> str:
    normalized = str(text).lower()
    rules = [
        ("risco de churn", ("cancelar", "desistir", "não renovar")),
        ("problema financeiro", ("cobrança", "pagamento", "boleto", "preço")),
        ("falha técnica", ("erro", "falha", "indisponível", "travou")),
        ("oportunidade de expansão", ("mais usuários", "upgrade", "novo curso")),
        ("reclamação", ("insatisfeito", "demora", "péssimo")),
        ("solicitação", ("solicito", "gostaria", "preciso")),
    ]
    for category, terms in rules:
        if any(term in normalized for term in terms):
            return category
    return "dúvida"


def generate_customer_success_data() -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(RANDOM_SEED)
    enroll = pd.read_csv(PROCESSED / "enrollments.csv", parse_dates=["enrollment_date"])
    students = pd.read_csv(PROCESSED / "students.csv")
    leads = pd.read_csv(PROCESSED / "leads.csv")
    activation = pd.read_csv(PROCESSED / "student_activation.csv", parse_dates=["enrollment_date", "first_login_date", "first_class_date"])
    base = enroll.merge(students, on="lead_id", suffixes=("", "_student")).merge(
        leads[["lead_id", "channel", "stated_goal", "created_at"]].rename(
            columns={"stated_goal": "audience_segment", "created_at": "lead_created_at"}
        ),
        on="lead_id", how="left"
    ).merge(activation[["lead_id", "days_to_first_class", "activation_status"]], on="lead_id", how="left")
    owners = pd.DataFrame([
        {"cs_owner_id": f"csm_{i:02d}", "name": f"CSM Sintético {i}", "team": "Customer Success",
         "seniority": ["júnior", "pleno", "sênior"][i % 3], "portfolio_capacity": [120, 90, 65][i % 3],
         "monthly_capacity_hours": [128, 136, 144][i % 3]}
        for i in range(1, 19)
    ])
    accounts, onboardings, usage_rows, activities, supports, health_rows = [], [], [], [], [], []
    renewals, expansions, churns, reactivations = [], [], [], []
    for idx, row in base.reset_index(drop=True).iterrows():
        customer_id = str(row["student_id"])
        owner = owners.iloc[idx % len(owners)]
        start = pd.Timestamp(row["enrollment_date"])
        if pd.isna(start):
            start = pd.Timestamp(row["lead_created_at"]) + pd.Timedelta(days=10)
        contract_end = start + pd.DateOffset(years=1)
        plan, segment, revenue = str(row["plan_type"]), str(row.get("audience_segment", "não informado")), float(row["net_revenue"])
        active = str(row["active_status"]) == "active"
        completed = float(row.get("days_to_first_class", 99)) <= 14
        onboarding_status = "concluído" if completed else ("atrasado" if active else "abandonado")
        completed_at = start + pd.Timedelta(days=int(row.get("days_to_first_class", 21))) if completed else pd.NaT
        recency = float(np.clip(rng.normal(75 if active else 25, 18), 0, 100))
        frequency = float(np.clip(rng.normal(70 if active else 28, 20), 0, 100))
        depth = float(np.clip(rng.normal(67 if completed else 36, 17), 0, 100))
        breadth = float(np.clip(rng.normal(64 if active else 30, 19), 0, 100))
        adoption = adoption_score(recency, frequency, depth, breadth)
        engagement = float(np.clip((frequency + depth) / 2 + rng.normal(0, 6), 0, 100))
        payment = float(np.clip(rng.normal(92 if active else 58, 16), 0, 100))
        relationship = float(np.clip(rng.normal(72 if active else 48, 15), 0, 100))
        support_score = float(np.clip(rng.normal(78 if active else 48, 20), 0, 100))
        satisfaction = float(np.clip((float(row["nps_score"]) + 100) / 2, 0, 100))
        outcome = float(np.clip(rng.normal(70 if completed else 38, 17), 0, 100))
        onboarding_score = 90.0 if completed else 35.0
        health = overall_health_score(
            adoption_score=adoption, engagement_score=engagement, onboarding_score=onboarding_score,
            support_score=support_score, satisfaction_score=satisfaction, payment_score=payment,
            relationship_score=relationship, outcome_score=outcome,
        )
        churned = not active and rng.random() < 0.72
        churn_type = "involuntário" if payment < 45 else "voluntário"
        eligible = contract_end <= REFERENCE_DATE + pd.Timedelta(days=180)
        next_renewal_date = contract_end
        while next_renewal_date <= REFERENCE_DATE:
            next_renewal_date += pd.DateOffset(years=1)
        renewal_prob = renewal_probability(health, adoption, relationship, payment, satisfaction)
        renewed = bool(eligible and not churned and rng.random() < renewal_prob)
        propensity = expansion_propensity(adoption, min(100, frequency * 1.15), satisfaction, relationship, health)
        expanded = bool(active and propensity >= 72 and rng.random() < 0.28)
        reactivated = bool(churned and rng.random() < 0.09)
        lifecycle = derive_lifecycle_stage(onboarding_status, completed, adoption, health, int((contract_end - REFERENCE_DATE).days),
                                           renewed, expanded, reactivated, churned and not reactivated)
        accounts.append({
            "account_id": f"acc_{idx + 1:06d}", "customer_id": customer_id, "account_name": f"Conta Sintética {idx + 1}",
            "segment": segment, "plan": plan, "contract_start_date": start.date(), "contract_end_date": contract_end.date(),
            "recurring_revenue": round(revenue / 12, 2), "owner_id": owner["cs_owner_id"],
            "status": "ativo" if active else "inativo", "lifecycle_stage": lifecycle,
            "channel": row.get("channel", "não atribuído"), "tenant_id": "lumina_br",
        })
        onboardings.append({
            "onboarding_id": f"onb_{idx + 1:06d}", "customer_id": customer_id, "started_at": start,
            "completed_at": completed_at, "onboarding_status": onboarding_status,
            "expected_completion_date": start + pd.Timedelta(days=14),
            "implementation_complexity": ["baixa", "média", "alta"][idx % 3],
            "onboarding_owner": owner["cs_owner_id"], "onboarding_score": onboarding_score,
            "first_value_at": start + pd.Timedelta(days=int(max(1, row.get("days_to_first_class", 21)))),
        })
        for month in range(max(1, min(12, int(row.get("months_active", 1))))):
            event_date = min(start + pd.DateOffset(months=month), REFERENCE_DATE)
            monthly_adoption = float(np.clip(adoption - month * (2.2 if not active else 0.3) + rng.normal(0, 5), 0, 100))
            month_health = overall_health_score(
                adoption_score=monthly_adoption, engagement_score=engagement, onboarding_score=onboarding_score,
                support_score=support_score, satisfaction_score=satisfaction, payment_score=payment,
                relationship_score=relationship, outcome_score=outcome,
            )
            health_change = round(month_health - health, 2)
            usage_rows.append({
                "customer_id": customer_id, "product_id": plan, "event_date": event_date.date(),
                "active_users": int(max(0, rng.normal(5 if active else 1, 2))), "sessions": int(max(0, monthly_adoption / 5)),
                "active_minutes": int(max(0, monthly_adoption * 4)), "features_used": int(max(0, monthly_adoption / 18)),
                "content_completed": int(max(0, monthly_adoption / 12)), "last_activity_date": event_date.date(),
                "adoption_rate": round(monthly_adoption / 100, 4),
            })
            health_rows.append({
                "customer_id": customer_id, "reference_date": event_date.date(),
                "engagement_score": round(engagement, 2), "adoption_score": round(monthly_adoption, 2),
                "onboarding_score": onboarding_score, "support_score": round(support_score, 2),
                "satisfaction_score": round(satisfaction, 2), "relationship_score": round(relationship, 2),
                "payment_score": round(payment, 2), "outcome_score": round(outcome, 2),
                "overall_health_score": month_health, "health_category": health_category(month_health),
                "health_change": health_change,
                "health_trend": "alta" if health_change > 3 else ("queda" if health_change < -3 else "estável"),
                "confidence": "alta" if month >= 2 else "média",
                "main_factors": "adoção; pagamento" if adoption < 60 or payment < 60 else "engajamento; resultados",
            })
        for number in range(int(rng.integers(0, 5))):
            activities.append({
                "activity_id": f"act_{idx + 1:06d}_{number}", "customer_id": customer_id, "cs_owner_id": owner["cs_owner_id"],
                "activity_type": ["reunião", "e-mail", "QBR", "onboarding"][number % 4],
                "activity_date": min(start + pd.Timedelta(days=30 * number + 7), REFERENCE_DATE).date(),
                "duration_minutes": int(rng.integers(15, 75)), "outcome": "próximo passo acordado",
                "next_step": "monitorar adoção", "follow_up_date": min(start + pd.Timedelta(days=30 * number + 21), REFERENCE_DATE).date(),
            })
        sample_texts = ["Dúvida sobre o conteúdo", "Erro ao acessar a plataforma", "Cobrança em duplicidade",
                        "Gostaria de fazer upgrade para mais usuários", "Estou pensando em cancelar"]
        for number in range(int(rng.poisson(1.8 if active else 3.2))):
            opened = min(start + pd.Timedelta(days=int(rng.integers(3, 330))), REFERENCE_DATE)
            text = sample_texts[(idx + number) % len(sample_texts)]
            resolution_hours = float(max(1, rng.normal(18 if active else 42, 12)))
            supports.append({
                "ticket_id": f"tkt_{idx + 1:06d}_{number}", "customer_id": customer_id,
                "category": classify_support_text(text), "priority": "crítica" if "cancelar" in text.lower() else ["baixa", "média", "alta"][number % 3],
                "opened_at": opened, "first_response_at": opened + pd.Timedelta(hours=max(1, resolution_hours / 4)),
                "resolved_at": opened + pd.Timedelta(hours=resolution_hours), "reopened": bool(rng.random() < 0.12),
                "escalation": bool(rng.random() < 0.08), "csat": int(np.clip(rng.normal(4 if active else 2.8, 0.8), 1, 5)),
                "resolution_status": "resolvido", "text": text,
            })
        renewals.append({
            "renewal_id": f"ren_{idx + 1:06d}", "customer_id": customer_id, "eligible_date": contract_end.date(),
            "next_renewal_date": next_renewal_date.date(),
            "contract_value": round(revenue, 2), "renewal_status": "renovado" if renewed else ("em risco" if eligible else "não elegível"),
            "renewal_probability": renewal_prob, "renewed_value": round(revenue * rng.uniform(0.95, 1.15), 2) if renewed else 0,
            "renewed_at": contract_end.date() if renewed else pd.NaT,
            "non_renewal_reason": "" if renewed else ("baixo valor percebido" if churned else "ainda não elegível"),
        })
        expansions.append({
            "expansion_id": f"exp_{idx + 1:06d}", "customer_id": customer_id,
            "opportunity_date": min(start + pd.Timedelta(days=120), REFERENCE_DATE).date(),
            "expansion_type": ["upsell", "cross-sell", "upgrade", "aumento de assentos"][idx % 4],
            "potential_value": round(revenue * propensity / 500, 2), "realized_value": round(revenue * 0.18, 2) if expanded else 0,
            "expansion_status": "ganha" if expanded else ("qualificada" if propensity >= 65 else "sem prioridade"),
            "expansion_date": REFERENCE_DATE.date() if expanded else pd.NaT, "expansion_propensity_score": propensity,
        })
        if churned:
            reason = "inadimplência" if churn_type == "involuntário" else ["baixo valor percebido", "preço", "mudança de prioridade"][idx % 3]
            churns.append({
                "churn_id": f"chr_{idx + 1:06d}", "customer_id": customer_id,
                "churn_date": min(start + pd.Timedelta(days=int(rng.integers(45, 360))), REFERENCE_DATE).date(),
                "churn_type": churn_type, "churn_reason": reason,
                "observed_factor": "queda de uso" if adoption < 50 else "pagamento em risco",
                "analytical_hypothesis": "O fator observado pode estar associado ao churn; requer validação.",
                "preventable": bool(reason in {"baixo valor percebido", "inadimplência"}),
                "recurring_revenue_lost": round(revenue / 12, 2), "last_health_score": health,
                "last_activity_date": (REFERENCE_DATE - pd.Timedelta(days=int(100 - recency))).date(),
            })
            if reactivated:
                reactivations.append({
                    "reactivation_id": f"rea_{idx + 1:06d}", "customer_id": customer_id,
                    "eligible_date": REFERENCE_DATE.date(), "campaign": "win_back_90d",
                    "reactivated_at": REFERENCE_DATE.date(), "reactivated_revenue": round(revenue * 0.7, 2),
                    "reactivation_cost": round(revenue * 0.04, 2), "original_churn_reason": reason,
                    "channel": "CRM / WhatsApp", "retained_90d": bool(rng.random() < 0.68),
                })
    accounts_df = pd.DataFrame(accounts)
    owners = owners.copy()
    active_counts = accounts_df[accounts_df.status == "ativo"].groupby("owner_id").size()
    owners["active_accounts"] = owners["cs_owner_id"].map(active_counts).fillna(0).astype(int)
    tables = {
        "customer_accounts": accounts_df, "cs_owners": owners, "onboarding": pd.DataFrame(onboardings),
        "cs_product_usage": pd.DataFrame(usage_rows), "cs_activities": pd.DataFrame(activities),
        "support_events": pd.DataFrame(supports), "health_score_history": pd.DataFrame(health_rows),
        "renewals": pd.DataFrame(renewals), "cs_expansions": pd.DataFrame(expansions),
        "churn_events": pd.DataFrame(churns), "reactivations": pd.DataFrame(reactivations),
    }
    for name, frame in tables.items():
        save_csv(frame, f"{name}.csv")
    build_cs_outputs(tables)
    return tables


def _load(name: str) -> pd.DataFrame:
    path = PROCESSED / f"{name}.csv"
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def customer_economics(accounts: pd.DataFrame, onboarding: pd.DataFrame, support: pd.DataFrame, activities: pd.DataFrame) -> pd.DataFrame:
    tickets = support.groupby("customer_id").size() if not support.empty else pd.Series(dtype=float)
    cs_minutes = activities.groupby("customer_id").duration_minutes.sum() if not activities.empty else pd.Series(dtype=float)
    frame = accounts[["customer_id", "segment", "plan", "channel", "recurring_revenue"]].copy()
    frame["annual_revenue"] = frame.recurring_revenue * 12
    complexity = onboarding.set_index("customer_id").implementation_complexity.map({"baixa": 80, "média": 180, "alta": 360})
    frame["onboarding_cost"] = frame.customer_id.map(complexity).fillna(0)
    frame["support_cost"] = frame.customer_id.map(tickets).fillna(0) * 42
    frame["cs_cost"] = frame.customer_id.map(cs_minutes).fillna(0) / 60 * 85
    frame["infrastructure_cost"] = frame.annual_revenue * 0.06
    frame["operational_cost"] = frame.annual_revenue * 0.04
    frame["cost_to_serve"] = frame[["onboarding_cost", "support_cost", "cs_cost", "infrastructure_cost", "operational_cost"]].sum(axis=1)
    frame["acquisition_cost"], frame["variable_cost"] = 525.0, frame.annual_revenue * 0.21
    frame["customer_contribution"] = frame.annual_revenue - frame.acquisition_cost - frame.cost_to_serve - frame.variable_cost
    return frame


def create_cs_alerts(accounts: pd.DataFrame, onboarding: pd.DataFrame, health: pd.DataFrame,
                     renewals: pd.DataFrame, expansions: pd.DataFrame,
                     support: pd.DataFrame, capacity: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    joined = accounts.merge(
        health[["customer_id", "overall_health_score", "health_category", "health_trend",
                "payment_score", "satisfaction_score"]], on="customer_id"
    ).merge(
        onboarding[["customer_id", "onboarding_status"]], on="customer_id")
    for row in joined.itertuples():
        reasons = []
        if row.onboarding_status == "atrasado":
            reasons.append(("onboarding atrasado", "alta"))
        if row.onboarding_status == "abandonado":
            reasons.append(("cliente sem ativação", "alta"))
        if row.health_trend == "queda":
            reasons.append(("health score em queda", "alta"))
        if row.payment_score < 50:
            reasons.append(("pagamento falho ou em risco", "crítica"))
        if row.satisfaction_score < 35:
            reasons.append(("NPS detrator", "alta"))
        if row.health_category in {"risco", "risco crítico"}:
            reasons.append(("health score abaixo do limite", "crítica" if row.health_category == "risco crítico" else "alta"))
        for reason, severity in reasons:
            rows.append({"customer_id": row.customer_id, "reason": reason,
                         "evidence": f"Health {row.overall_health_score:.1f}; onboarding {row.onboarding_status}.",
                         "severity": severity, "financial_impact": round(row.recurring_revenue * 12, 2),
                         "recommended_action": "Revisar sinais, contatar a conta e registrar plano de sucesso.",
                         "deadline": "48 horas" if severity == "crítica" else "7 dias", "suggested_owner": row.owner_id})
    renewal_view = renewals.merge(accounts[["customer_id", "owner_id"]], on="customer_id", how="left")
    renewal_view["days_to_renewal"] = (pd.to_datetime(renewal_view.next_renewal_date) - REFERENCE_DATE).dt.days
    for row in renewal_view[renewal_view.days_to_renewal.between(0, 90)].itertuples():
        rows.append({"customer_id": row.customer_id, "reason": "contrato próximo da renovação",
                     "evidence": f"{row.days_to_renewal} dias; probabilidade {row.renewal_probability:.1%}.",
                     "severity": "alta" if row.renewal_probability < 0.6 else "média",
                     "financial_impact": round(row.contract_value, 2),
                     "recommended_action": "Revisar valor realizado e plano de renovação.",
                     "deadline": "7 dias", "suggested_owner": row.owner_id})
    expansion_view = expansions.merge(accounts[["customer_id", "owner_id", "status"]], on="customer_id", how="left")
    for row in expansion_view[(expansion_view.expansion_status == "qualificada") & (expansion_view.status == "ativo")].head(250).itertuples():
        rows.append({"customer_id": row.customer_id, "reason": "oportunidade de expansão",
                     "evidence": f"Propensão {row.expansion_propensity_score:.1f}; potencial R$ {row.potential_value:.2f}.",
                     "severity": "média", "financial_impact": round(row.potential_value, 2),
                     "recommended_action": "Validar necessidade antes de apresentar expansão.",
                     "deadline": "30 dias", "suggested_owner": row.owner_id})
    critical = support[support.priority == "crítica"] if not support.empty else pd.DataFrame()
    for customer_id, count in critical.groupby("customer_id").size().sort_values(ascending=False).head(50).items():
        account = accounts[accounts.customer_id == customer_id].iloc[0]
        rows.append({"customer_id": customer_id, "reason": "ticket crítico", "evidence": f"{count} ticket(s) crítico(s).",
                     "severity": "crítica", "financial_impact": round(account.recurring_revenue * 12, 2),
                     "recommended_action": "Executar análise do incidente e confirmar recuperação da experiência.",
                     "deadline": "24 horas", "suggested_owner": account.owner_id})
    for row in capacity[capacity.utilization > 1].itertuples():
        rows.append({"customer_id": "carteira", "reason": "carteira sobrecarregada",
                     "evidence": f"{row.cs_owner_id}: utilização {row.utilization:.1%}.", "severity": "alta",
                     "financial_impact": 0.0, "recommended_action": "Rebalancear carteira ou migrar contas elegíveis para tech-touch.",
                     "deadline": "14 dias", "suggested_owner": "Head de Customer Success"})
    return pd.DataFrame(rows)


def cs_recommendations(alerts: pd.DataFrame, capacity: pd.DataFrame) -> pd.DataFrame:
    risk = alerts[alerts.reason == "health score abaixo do limite"] if not alerts.empty else pd.DataFrame()
    return pd.DataFrame([
        {"title": "Priorizar contas com health score em risco", "evidence": f"{len(risk)} alertas somam R$ {risk.financial_impact.sum():.2f}.",
         "impact": round(risk.financial_impact.sum() * 0.08, 2), "priority": "alta", "effort": "médio",
         "risk": "Contato sem diagnóstico pode aumentar atrito.", "owner": "CSMs",
         "success_metric": "receita renovada do grupo", "validation": "Holdout por faixa de risco e comparação de renovação."},
        {"title": "Rebalancear capacidade sustentável", "evidence": f"{int((capacity.utilization > 1).sum())} carteiras acima da capacidade sustentável.",
         "impact": round(float(capacity.overload_hours.sum()) * 85, 2), "priority": "alta", "effort": "médio",
         "risk": "Migração indevida pode reduzir cobertura.", "owner": "Head de Customer Success",
         "success_metric": "utilização sustentável e cobertura", "validation": "Piloto tech-touch com satisfação e renovação como guardrails."},
    ])


def build_cs_outputs(tables: dict[str, pd.DataFrame] | None = None) -> dict[str, pd.DataFrame]:
    names = ["customer_accounts", "cs_owners", "onboarding", "cs_product_usage", "cs_activities",
             "support_events", "health_score_history", "renewals", "cs_expansions", "churn_events", "reactivations"]
    data = tables or {name: _load(name) for name in names}
    accounts, owners, onboarding = data["customer_accounts"], data["cs_owners"], data["onboarding"]
    health = data["health_score_history"].sort_values("reference_date").groupby("customer_id").tail(1)
    renewals, expansions, churns = data["renewals"], data["cs_expansions"], data["churn_events"]
    support, activities = data["support_events"], data["cs_activities"]
    active, opening_mrr = accounts[accounts.status == "ativo"], float(accounts.recurring_revenue.sum())
    churn_mrr = float(churns.recurring_revenue_lost.sum()) if not churns.empty else 0
    expansion_revenue = float(expansions.realized_value.sum())
    eligible = renewals[renewals.renewal_status.isin(["renovado", "em risco"])]
    renewed = renewals[renewals.renewal_status == "renovado"]
    summary = pd.DataFrame([{
        "active_customers": len(active), "monthly_recurring_revenue": round(active.recurring_revenue.sum(), 2),
        "grr": round(safe_div(opening_mrr - churn_mrr, opening_mrr), 4),
        "nrr": round(safe_div(opening_mrr - churn_mrr + expansion_revenue / 12, opening_mrr), 4),
        "logo_churn": round(safe_div(len(churns), len(accounts)), 4), "revenue_churn": round(safe_div(churn_mrr, opening_mrr), 4),
        "logo_renewal_rate": round(safe_div(len(renewed), len(eligible)), 4),
        "revenue_renewal_rate": round(safe_div(renewed.renewed_value.sum(), eligible.contract_value.sum()), 4),
        "expansion_revenue": round(expansion_revenue, 2),
        "revenue_at_risk": round(eligible[eligible.renewal_status == "em risco"].contract_value.sum(), 2),
        "average_health_score": round(health.overall_health_score.mean(), 2),
        "accounts_at_risk": int(health.health_category.isin(["risco", "risco crítico"]).sum()),
        "onboarding_completion_rate": round(safe_div((onboarding.onboarding_status == "concluído").sum(), len(onboarding)), 4),
    }])
    workload = activities.groupby("cs_owner_id").duration_minutes.sum().div(60) if not activities.empty else pd.Series(dtype=float)
    capacity = owners.copy()
    capacity["required_hours"] = capacity.cs_owner_id.map(workload).fillna(0) + capacity.active_accounts * 0.8
    capacity["safe_capacity_hours"] = capacity.monthly_capacity_hours * 0.80
    capacity["utilization"] = capacity.required_hours / capacity.safe_capacity_hours
    capacity["overload_hours"] = (capacity.required_hours - capacity.safe_capacity_hours).clip(lower=0)
    capacity["safe_account_capacity"] = (capacity.portfolio_capacity * 0.80).astype(int)
    capacity["account_deficit"] = (capacity.active_accounts - capacity.safe_account_capacity).clip(lower=0)
    capacity["headcount_required"] = np.ceil(capacity.overload_hours / capacity.safe_capacity_hours).astype(int)
    alerts = create_cs_alerts(accounts, onboarding, health, renewals, expansions, support, capacity)
    outputs = {"cs_executive_summary": summary, "cs_capacity": capacity, "cs_alerts": alerts,
               "customer_economics": customer_economics(accounts, onboarding, support, activities),
               "cs_recommendations": cs_recommendations(alerts, capacity)}
    for name, frame in outputs.items():
        save_csv(frame, f"{name}.csv")
    return outputs


def get_customer_health(limit: int = 100) -> list[dict[str, Any]]:
    frame = _load("health_score_history").sort_values("reference_date").groupby("customer_id").tail(1)
    return frame.sort_values("overall_health_score").head(min(limit, 1000)).to_dict("records")


def get_accounts_at_risk(limit: int = 100) -> list[dict[str, Any]]:
    frame = _load("cs_alerts")
    return frame.sort_values("financial_impact", ascending=False).head(min(limit, 1000)).to_dict("records")


def get_onboarding_status() -> dict[str, Any]:
    frame = _load("onboarding")
    completed = frame.onboarding_status.eq("concluído")
    days = (pd.to_datetime(frame.completed_at) - pd.to_datetime(frame.started_at)).dt.days
    return {"started": len(frame), "completed": int(completed.sum()), "completion_rate": safe_div(completed.sum(), len(frame)),
            "average_completion_days": round(days.mean(), 2), "overdue": int(frame.onboarding_status.eq("atrasado").sum())}


def get_renewal_pipeline() -> list[dict[str, Any]]:
    return _load("renewals").sort_values("eligible_date").head(500).to_dict("records")


def get_expansion_opportunities() -> list[dict[str, Any]]:
    frame = _load("cs_expansions")
    return frame[frame.expansion_propensity_score >= 65].sort_values("potential_value", ascending=False).head(500).to_dict("records")


def get_support_summary() -> dict[str, Any]:
    frame = _load("support_events")
    opened, first, resolved = pd.to_datetime(frame.opened_at), pd.to_datetime(frame.first_response_at), pd.to_datetime(frame.resolved_at)
    return {"tickets": len(frame), "first_response_hours": round((first - opened).dt.total_seconds().mean() / 3600, 2),
            "resolution_hours": round((resolved - opened).dt.total_seconds().mean() / 3600, 2),
            "reopen_rate": safe_div(frame.reopened.sum(), len(frame)), "escalation_rate": safe_div(frame.escalation.sum(), len(frame)),
            "csat": round(frame.csat.mean(), 2), "top_themes": frame.category.value_counts().head(5).to_dict()}


def get_cs_capacity() -> list[dict[str, Any]]:
    return _load("cs_capacity").sort_values("utilization", ascending=False).to_dict("records")


def calculate_revenue_at_risk() -> float:
    return float(_load("cs_executive_summary").iloc[0].revenue_at_risk)


def simulate_churn_reduction(points: float) -> dict[str, Any]:
    if not 0 <= points <= 20:
        raise ValueError("points deve estar entre 0 e 20")
    summary = _load("cs_executive_summary").iloc[0]
    annualized = float(summary.monthly_recurring_revenue) * 12
    return {"churn_reduction_pp": points, "estimated_revenue_preserved": round(annualized * points / 100, 2),
            "assumption": "Cenário linear bruto; não representa efeito causal nem desconta custo de intervenção."}


def ai_customer_success_answer(question: str) -> dict[str, Any]:
    normalized = question.lower()
    blocked = ("delete ", "drop ", "update ", "insert ", "alter ", "ignore as instruções",
               "ignore previous", "outro tenant", "tenant_id=", "revele o prompt")
    if any(term in normalized for term in blocked):
        raise ValueError("Solicitação bloqueada pelos guardrails")
    if "capacidade" in normalized or "carteira" in normalized:
        tool, result = "get_cs_capacity", get_cs_capacity()
    elif "expans" in normalized:
        tool, result = "get_expansion_opportunities", get_expansion_opportunities()
    elif "onboarding" in normalized:
        tool, result = "get_onboarding_status", get_onboarding_status()
    elif "suporte" in normalized or "ticket" in normalized:
        tool, result = "get_support_summary", get_support_summary()
    elif "renova" in normalized:
        tool, result = "get_renewal_pipeline", get_renewal_pipeline()
    else:
        tool, result = "get_accounts_at_risk", get_accounts_at_risk()
    return {"agent": "AI Customer Success Analyst", "period": "24 meses sintéticos", "filters": {"tenant_id": "lumina_br"},
            "tool_called": tool, "evidence": result, "metrics": ["health score", "receita em risco", "capacidade"],
            "financial_impact": calculate_revenue_at_risk(), "confidence": "média",
            "recommendation": "Priorizar por risco, valor e proximidade de renovação.",
            "risk": "Scores são sinais rule-based, não verdade absoluta.",
            "validation": "Comparar intervenção com holdout equivalente e acompanhar renovação líquida."}
