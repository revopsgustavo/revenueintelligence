from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "src"))
from revenue_intelligence import executive_metrics
from semantic_service import acquisition_view, attribution_view, data_quality_view, experiments_view, models_view
from utils import brl, br_pct

st.set_page_config(page_title="Revenue Governance", layout="wide")
st.title("Revenue Governance")
st.caption("Uma camada semântica compartilhada com a API. Atribuição distribui crédito e não prova incrementalidade.")

metrics = executive_metrics()
cols = st.columns(5)
cols[0].metric("Receita bruta", brl(metrics["gross_revenue"]))
cols[1].metric("Receita reconhecida líquida", brl(metrics["net_revenue"]))
cols[2].metric("Margem de contribuição", brl(metrics["contribution_margin"]))
cols[3].metric("Investimento", brl(metrics["marketing_spend"]))
cols[4].metric("CAC blended", brl(metrics["blended_cac"]))

tabs = st.tabs(["Aquisição", "Atribuição", "Experimentos", "Data Trust", "Forecast", "Modelos preditivos"])
with tabs[0]:
    acquisition = pd.DataFrame(acquisition_view(100)["rows"])
    st.plotly_chart(px.bar(acquisition, x="channel", y="spend", color="cac",
                           title="Investimento e CAC por canal"), use_container_width=True)
    st.dataframe(acquisition, use_container_width=True, hide_index=True)
with tabs[1]:
    attribution_contract = attribution_view(1000)
    attribution = pd.DataFrame(attribution_contract["rows"])
    selected_model = st.selectbox("Modelo", sorted(attribution.model.unique()))
    model_data = attribution[attribution.model == selected_model]
    st.plotly_chart(px.bar(model_data, x="channel", y="attributed_revenue",
                           title=f"Receita atribuída — {selected_model}"), use_container_width=True)
    st.dataframe(pd.DataFrame(attribution_contract["reconciliation"]), use_container_width=True, hide_index=True)
    st.warning(attribution_contract["warning"])
with tabs[2]:
    experiments = pd.DataFrame(experiments_view()["rows"])
    st.dataframe(experiments, use_container_width=True, hide_index=True)
with tabs[3]:
    trust = data_quality_view()
    history = pd.DataFrame(trust["trust"])
    current = history.iloc[-1]
    st.metric("Data Trust Score", f"{current.data_trust_score:.1f}/100")
    components = current[["completeness", "uniqueness", "referential_integrity",
                          "reconciliation", "freshness", "identity"]].rename_axis("componente").reset_index(name="score")
    st.plotly_chart(px.bar(components, x="componente", y="score", range_y=[0, 100]),
                    use_container_width=True)
    st.dataframe(pd.DataFrame(trust["checks"]), use_container_width=True, hide_index=True)
with tabs[4]:
    forecast = pd.read_csv(ROOT / "data" / "processed" / "revenue_forecast.csv")
    evaluation = pd.read_csv(ROOT / "data" / "processed" / "forecast_metrics.csv")
    st.plotly_chart(px.line(forecast, x="month", y=["forecast", "lower_80", "upper_80"],
                            title="Forecast e intervalo de 80%"), use_container_width=True)
    st.dataframe(evaluation, use_container_width=True, hide_index=True)
with tabs[5]:
    contract = models_view(limit=500)
    registry = pd.DataFrame([{
        "modelo": item["model_name"], "versão": item["model_version"],
        "PR-AUC": item["test_metrics"]["pr_auc"], "baseline": item["baseline_metrics"]["pr_auc"],
        "ROC-AUC": item["test_metrics"]["roc_auc"], "Brier": item["test_metrics"]["brier"],
        "lift_top_10": item["lift_at_10pct"], "teste_início": item["test_start"],
    } for item in contract["models"]])
    st.dataframe(registry, use_container_width=True, hide_index=True)
    chosen = st.selectbox("Modelo preditivo", registry["modelo"].tolist())
    scores = pd.DataFrame(contract["scores"])
    scores = scores[scores.model_name == chosen]
    st.plotly_chart(px.histogram(scores, x="score", color="risk_band",
                                 title="Distribuição das pontuações no teste temporal"),
                    use_container_width=True)
    st.subheader("Métricas por segmento")
    segments = pd.DataFrame(contract["segment_metrics"])
    st.dataframe(segments[segments.model_name == chosen], use_container_width=True, hide_index=True)
    st.subheader("Explicabilidade global")
    explanations = pd.DataFrame(contract["explanations"])
    st.dataframe(explanations[explanations.model_name == chosen], use_container_width=True, hide_index=True)
    st.warning(contract["warning"])
