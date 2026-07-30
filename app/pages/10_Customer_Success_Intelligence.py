from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "src"))
from customer_success import ai_customer_success_answer, simulate_churn_reduction
from utils import brl, br_pct

DATA = ROOT / "data" / "processed"
st.set_page_config(page_title="Customer Success Intelligence", layout="wide")
st.title("Customer Success Intelligence")
st.caption("Saúde, retenção, renovação, expansão, custo de servir e capacidade. Dados sintéticos; sinais não demonstram causalidade.")


@st.cache_data
def load(name):
    return pd.read_csv(DATA / f"{name}.csv")


summary = load("cs_executive_summary").iloc[0]
accounts, onboarding = load("customer_accounts"), load("onboarding")
health, renewals = load("health_score_history"), load("renewals")
expansions, support = load("cs_expansions"), load("support_events")
capacity, alerts = load("cs_capacity"), load("cs_alerts")
economics, recommendations = load("customer_economics"), load("cs_recommendations")

tabs = st.tabs(["Visão executiva", "Onboarding", "Health", "Renovação", "Expansão", "Suporte", "Capacidade", "Alertas e IA"])
with tabs[0]:
    cols = st.columns(6)
    cols[0].metric("Clientes ativos", f"{int(summary.active_customers):,}".replace(",", "."))
    cols[1].metric("MRR", brl(summary.monthly_recurring_revenue))
    cols[2].metric("GRR", br_pct(summary.grr))
    cols[3].metric("NRR", br_pct(summary.nrr))
    cols[4].metric("Logo churn", br_pct(summary.logo_churn))
    cols[5].metric("Receita em risco", brl(summary.revenue_at_risk))
    cols = st.columns(5)
    cols[0].metric("Renewal rate", br_pct(summary.logo_renewal_rate))
    cols[1].metric("Expansão", brl(summary.expansion_revenue))
    cols[2].metric("Health médio", f"{summary.average_health_score:.1f}")
    cols[3].metric("Contas em risco", int(summary.accounts_at_risk))
    cols[4].metric("Conclusão onboarding", br_pct(summary.onboarding_completion_rate))
    st.dataframe(recommendations, use_container_width=True, hide_index=True)
with tabs[1]:
    status = onboarding.onboarding_status.value_counts().rename_axis("status").reset_index(name="clientes")
    st.plotly_chart(px.bar(status, x="status", y="clientes", title="Status do onboarding"), use_container_width=True)
    completed_days = (pd.to_datetime(onboarding.completed_at) - pd.to_datetime(onboarding.started_at)).dt.days
    st.metric("Tempo médio até conclusão", f"{completed_days.mean():.1f} dias")
    st.dataframe(onboarding[onboarding.onboarding_status != "concluído"].head(200), use_container_width=True, hide_index=True)
with tabs[2]:
    latest = health.sort_values("reference_date").groupby("customer_id").tail(1)
    distribution = latest.health_category.value_counts().rename_axis("categoria").reset_index(name="clientes")
    st.plotly_chart(px.bar(distribution, x="categoria", y="clientes", color="categoria", title="Distribuição do health score"), use_container_width=True)
    st.dataframe(latest.sort_values("overall_health_score").head(200), use_container_width=True, hide_index=True)
with tabs[3]:
    st.metric("Receita elegível em risco", brl(summary.revenue_at_risk))
    pipeline = renewals[renewals.renewal_status != "não elegível"].sort_values(["renewal_probability", "eligible_date"])
    st.dataframe(pipeline.head(300), use_container_width=True, hide_index=True)
with tabs[4]:
    qualified = expansions[expansions.expansion_status == "qualificada"].sort_values("potential_value", ascending=False)
    st.metric("Pipeline potencial", brl(qualified.potential_value.sum()))
    st.dataframe(qualified.head(300), use_container_width=True, hide_index=True)
with tabs[5]:
    cols = st.columns(4)
    opened, first, resolved = pd.to_datetime(support.opened_at), pd.to_datetime(support.first_response_at), pd.to_datetime(support.resolved_at)
    cols[0].metric("Tickets", len(support))
    cols[1].metric("Primeira resposta", f"{(first-opened).dt.total_seconds().mean()/3600:.1f} h")
    cols[2].metric("Resolução", f"{(resolved-opened).dt.total_seconds().mean()/3600:.1f} h")
    cols[3].metric("CSAT", f"{support.csat.mean():.1f}/5")
    themes = support.category.value_counts().rename_axis("tema").reset_index(name="tickets")
    st.plotly_chart(px.bar(themes, x="tema", y="tickets", title="Temas de suporte — classificação rule-based"), use_container_width=True)
with tabs[6]:
    st.caption("Capacidade segura considera 80% das horas nominais; 100% de ocupação não é sustentável.")
    st.plotly_chart(px.bar(capacity, x="cs_owner_id", y="utilization", color="utilization", title="Utilização por CSM"), use_container_width=True)
    st.dataframe(capacity.sort_values("utilization", ascending=False), use_container_width=True, hide_index=True)
with tabs[7]:
    st.dataframe(alerts.sort_values("financial_impact", ascending=False).head(300), use_container_width=True, hide_index=True)
    question = st.selectbox("Pergunta ao AI Customer Success Analyst", [
        "Quais clientes estão em maior risco?",
        "Qual receita está em risco nos próximos 90 dias?",
        "Quais problemas de onboarding estão afetando retenção?",
        "A capacidade atual do time de CS suporta a base prevista?",
        "Quais clientes possuem potencial de expansão?",
    ])
    if st.button("Analisar", type="primary"):
        st.json(ai_customer_success_answer(question))
    points = st.slider("Redução de churn para cenário", 0.0, 10.0, 2.0, 0.5)
    st.info(simulate_churn_reduction(points))
