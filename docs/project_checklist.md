# Checklist rastreável

| Domínio | Entrega | Status | Evidência |
|---|---|---:|---|
| Fundação | Docker Compose, health checks, volume e `.env.example` | Concluído | `docker-compose.yml` |
| Dados | Dados sintéticos, seed fixa e janela de 24 meses | Concluído | `src/generate_data.py` |
| Métricas | Fórmulas oficiais determinísticas | Concluído | `src/revenue_intelligence.py` |
| Governança | Evidência, hipótese, recomendação e validação | Concluído | `src/consultant_gap_finder.py` |
| IA | Modo mock rule-based e guardrails | Concluído | `src/ai_consultant.py`, `api/main.py` |
| API | Endpoints analíticos e validação | Parcial no runtime mínimo | `api/main.py`; teste requer instalação de FastAPI |
| Dashboard | Interface Streamlit em PT-BR | Concluído | `app/streamlit_app.py` |
| Qualidade | Checks, compileall e pytest | Concluído | `src/data_quality.py`, `tests/` |
| dbt | Projeto e modelos SQL demonstrativos | Parcial | `dbt/` |
| PostgreSQL | Serviço e persistência | Concluído na arquitetura | `docker-compose.yml` |
| ML/MLflow | Modelos preditivos | Não implementado | Bloqueado por regra local: ML requer autorização |
| n8n | Contrato de automação | Documentado | `docs/architecture.md` |
| Pós-venda | Dez entidades de Customer Success | Concluído | `src/customer_success.py` |
| Onboarding | Conclusão, atraso, TTFV e ativação | Concluído | `onboarding.csv` |
| Health | Score, histórico, tendência, fatores e confiança | Concluído | `health_score_history.csv` |
| Retenção | Churn, renovação, expansão e reativação | Concluído | arquivos processados de CS |
| Rentabilidade | Cost to Serve e Customer Contribution | Concluído | `customer_economics.csv` |
| Capacidade CS | Utilização sustentável, déficit e headcount | Concluído | `cs_capacity.csv` |
| Alertas CS | Evidência, severidade, impacto, ação e SLA | Concluído | `cs_alerts.csv` |
| Dashboard CS | Oito visões navegáveis | Concluído | `app/pages/10_Customer_Success_Intelligence.py` |
| AI CS Analyst | Ferramentas controladas e resposta estruturada | Concluído | `src/customer_success.py` |
| Ingestão | Contratos, hash, batch, watermark e idempotência | Concluído | `src/ingestion.py` |
| Finanças | Ledger e reconciliação financeira | Concluído | `src/financial_model.py` |
| Identidade | Match determinístico e métricas conhecidas | Concluído | `src/identity_resolution.py` |
| Atribuição | Seis modelos reconciliados | Concluído | `src/attribution.py` |
| Experimentos | Três resultados e decisão estatística/econômica | Concluído | `src/experimentation.py` |
| Data Trust | Score transparente com cap crítico | Concluído | `src/data_trust.py` |
| Semântica | Contratos compartilhados por API e governança | Concluído | `src/semantic_service.py` |
| Segurança | Filtro tenant, RLS e testes cross-tenant | Concluído no case | `src/tenant_security.py`, `dbt/migrations/` |
