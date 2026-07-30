# Revenue Intelligence Operating System

[![CI](https://github.com/revopsgustavo/revenueintelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/revopsgustavo/revenueintelligence/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Dados sintéticos](https://img.shields.io/badge/dados-100%25%20sint%C3%A9ticos-0A7C86)](docs/data_privacy_note.md)
[![Auditoria 9.0](https://img.shields.io/badge/auditoria-9.0%2F10-1F6FEB)](docs/structural_validation_report.md)

Sistema end-to-end de Revenue Intelligence para transformar aquisição, CRM, vendas,
finanças e Customer Success em decisões auditáveis de crescimento e rentabilidade.

O case utiliza exclusivamente dados sintéticos da **Lumina Digital**, uma EdTech fictícia,
e foi construído como portfólio técnico de RevOps, Analytics Engineering e Machine Learning.

![Dashboard executivo](docs/screenshots/executive-view.png)

## O problema

Crescimento de clientes não garante crescimento saudável. Uma operação pode aumentar volume
enquanto perde ticket, margem, qualidade de receita e capacidade de atendimento.

O sistema responde a perguntas como:

- Quais canais geram receita e margem, e não apenas leads?
- Quanto da variação de receita veio de volume e quanto veio de ticket?
- Quais clientes devem ser priorizados para retenção, renovação ou expansão?
- O forecast supera alternativas simples?
- Os modelos preditivos possuem sinal suficiente para orientar uma ação?
- Os números de marketing, vendas e finanças reconciliam?

## Resultados verificáveis

| Evidência | Resultado |
|---|---:|
| Janela sintética | 730 dias |
| Leads | 96.788 |
| Clientes/pedidos | 10.174 |
| Receita reconhecida líquida | R$ 19,5 milhões |
| Pipeline | 19/19 etapas |
| Testes automatizados | 65 aprovados |
| Reconciliação financeira | diferença zero |
| Atribuição | 6/6 modelos reconciliados |
| Data Trust Score | 99,4/100 |
| Modelos preditivos | 3 validados; 1 rejeitado |

O candidato de reembolso foi rejeitado depois da remoção de leakage por não apresentar
poder discriminatório suficiente. O resultado foi preservado no model registry e não foi
convertido em recomendação operacional.

## O que foi construído

- ingestão idempotente com contrato, watermark, hash e trilha de auditoria;
- ledger de pedidos, pagamentos, reembolsos, chargebacks, caixa e reconhecimento;
- resolução determinística de identidade com golden truth sintética;
- atribuição first touch, last touch, last non-direct, linear, position-based e time decay;
- experimentos com SRM, efeito, intervalo de confiança e relevância econômica;
- forecast walk-forward contra três baselines;
- decomposição Shapley de volume e ticket com resíduo zero;
- coortes com Kaplan–Meier e tratamento de censura;
- modelos de churn, renovação e expansão com holdout temporal e calibração;
- Customer Success Intelligence, capacidade, alertas e receita em risco;
- API FastAPI, dashboard Streamlit, dbt, Docker e segurança multi-tenant demonstrativa.

## Arquitetura

```mermaid
flowchart LR
    S["Fontes sintéticas"] --> I["Ingestão e contratos"]
    I --> R["Raw + auditoria"]
    S --> P["Processado + SQLite"]
    P --> F["Ledger financeiro"]
    P --> A["Analytics, forecast e ML"]
    P --> C["Customer Success"]
    F --> M["Camada semântica"]
    A --> M
    C --> M
    M --> API["FastAPI"]
    M --> UI["Streamlit"]
    P --> DBT["dbt / PostgreSQL"]
```

Detalhes: [arquitetura](docs/architecture.md) e
[contratos de dados](docs/data_contracts.md).

## Demonstração

| Visão executiva | Performance de canais |
|---|---|
| ![Visão executiva](docs/screenshots/dashboard.png) | ![Canais](docs/screenshots/channel-performance.png) |

| Consultor de gaps | Fechamento mensal |
|---|---|
| ![Consultor](docs/screenshots/consultant-view.png) | ![Fechamento](docs/screenshots/monthly-closing.png) |

## Execução local

Requisitos: Python 3.12 e Git.

```bash
git clone git@github.com:revopsgustavo/revenueintelligence.git
cd revenueintelligence
python -m venv .venv
```

Ative o ambiente virtual:

```powershell
# Windows
.\.venv\Scripts\Activate.ps1
```

```bash
# Linux ou macOS
source .venv/bin/activate
```

Instale e execute:

```bash
python -m pip install -r requirements.txt
python scripts/run_pipeline.py
python -m pytest
```

Dashboard:

```bash
python -m streamlit run app/streamlit_app.py
```

API:

```bash
python -m uvicorn api.main:app --reload
```

- Dashboard: [localhost:8501](http://localhost:8501)
- API: [localhost:8000](http://localhost:8000)
- OpenAPI: [localhost:8000/docs](http://localhost:8000/docs)
- Header exigido nos endpoints privados: `X-Tenant-ID: lumina_br`

Alternativa com containers:

```bash
docker compose up --build
```

## Estrutura

```text
api/          FastAPI e contratos HTTP
app/          dashboard Streamlit e páginas de governança
dbt/          staging, marts, testes e RLS demonstrativa
docs/         arquitetura, metodologias, auditorias e limitações
scripts/      pipeline e auditorias executáveis
src/          regras de negócio e modelos analíticos
tests/        testes unitários, de integração e reconciliação
```

## Aviso sobre dados e privacidade

Todos os dados são sintéticos. O repositório não contém dados pessoais reais,
informações sensíveis ou integrações com APIs externas. Consulte a
[nota de privacidade](docs/data_privacy_note.md).

## Governança analítica

- Atribuição distribui crédito; não comprova incrementalidade.
- Machine Learning é preditivo; não afirma causa raiz.
- Recomendações separam evidência, hipótese, impacto, risco e validação.
- Dados reais, APIs externas e informações pessoais não são utilizados.
- O sistema é um case local de portfólio, não uma aplicação pronta para produção regulada.

## Documentação

| Tema | Documento |
|---|---|
| Auditoria independente | [structural_validation_report.md](docs/structural_validation_report.md) |
| Validação pós-remediação | [post_remediation_validation.md](docs/post_remediation_validation.md) |
| Catálogo de métricas | [metric_catalog.md](docs/metric_catalog.md) |
| Machine Learning | [ml_methodology.md](docs/ml_methodology.md) |
| Customer Success | [customer_success_methodology.md](docs/customer_success_methodology.md) |
| Atribuição | [attribution_methodology.md](docs/attribution_methodology.md) |
| Experimentação | [experimentation_methodology.md](docs/experimentation_methodology.md) |
| Identidade | [identity_methodology.md](docs/identity_methodology.md) |
| Segurança e LGPD | [security_lgpd.md](docs/security_lgpd.md) |
| Limitações | [limitations.md](docs/limitations.md) |

## Stack

Python, pandas, NumPy, scikit-learn, FastAPI, Streamlit, Plotly, SQLite,
PostgreSQL, dbt, Docker e pytest.

## Licença

Distribuído sob a licença MIT. Consulte [LICENSE](LICENSE).
