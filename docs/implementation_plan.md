# Plano de implementação

## Objetivo

Entregar um sistema local, sintético e auditável para a Lumina Digital, com uma camada única de métricas, pipeline reproduzível, API, dashboard, recomendação rule-based e controles de governança.

## Fases e critérios de saída

1. **Fundação** — configuração, Docker Compose, variáveis de ambiente e estrutura modular.
2. **Dados** — geração determinística de 24 meses, persistência em CSV/SQLite e verificações.
3. **Revenue Analytics** — métricas oficiais de aquisição, receita, margem, lifecycle e planejamento.
4. **Produto** — API FastAPI, dashboard Streamlit e exportações.
5. **Governança** — catálogo, evidência, hipóteses, guardrails, LGPD e rastreabilidade.
6. **Validação** — geração, análises, compileall, pytest e auditoria final.

## Premissas técnicas

- Dados são exclusivamente sintéticos e usam semente 42.
- A IA é determinística e rule-based; não há chamada a API externa.
- Não há modelos de ML porque o AGENTS.md exige autorização explícita.
- Resultados associativos são tratados como indícios, nunca como causa raiz.
- PostgreSQL e dbt são arquitetura de produção demonstrativa; o fluxo local padrão usa CSV/SQLite para reduzir dependências operacionais.
