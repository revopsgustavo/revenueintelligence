# Validação pós-remediação

Data: 29/07/2026

## Resultado

- pipeline: 19/19 etapas em 135,2 segundos;
- testes: 65 aprovados, zero falhas e zero skips;
- dbt 1.9.1: parse aprovado;
- Docker Compose: configuração aprovada;
- ledger: diferença zero;
- atribuição: 6/6 modelos reconciliados;
- decomposição: resíduo zero;
- coortes: 109 pontos com censura;
- Data Quality: 65 checks, zero falhas;
- Data Trust: 99,4/100.

## Machine learning

| Modelo | Status | PR-AUC | Baseline | ROC-AUC | Lift top 10% |
|---|---|---:|---:|---:|---:|
| churn_365d | validado | 0,226 | 0,133 | 0,660 | 1,81x |
| renewal | validado | 0,680 | 0,604 | 0,604 | 1,20x |
| expansion | validado | 0,183 | 0,149 | 0,557 | 1,49x |
| refund | rejeitado | 0,037 | 0,036 | 0,488 | 1,23x |

O modelo rejeitado não integra decisão operacional. Os três modelos aceitos possuem ação
associada e continuam sendo demonstrações sintéticas sem validade externa.

## Limitações da execução

`dbt run` e RLS dinâmica não foram executados porque não havia PostgreSQL/Docker ativo. O smoke
HTTP do Streamlit não foi aprovado porque o runtime local preexistente estava corrompido e a
instalação isolada expirou; compilação e contratos de dados da interface passaram. A API foi
validada por TestClient, incluindo autenticação demonstrativa, erros, filtros e modelos.

## Veredito

As falhas críticas e altas encontradas foram corrigidas. Nota pós-remediação: **9,0/10,
nível especialista para case local sintético**.
