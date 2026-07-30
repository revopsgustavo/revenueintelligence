# Plano de remediação auditado

## Backlog concluído

| ID | Prioridade | Correção | Evidência |
|---|---|---|---|
| C-01 | P0 | Aplicar filtros de período na API | `test_metrics_period_filter_is_applied` |
| C-02 | P0 | Remover geração e features condicionadas ao target | `test_feature_contract_blocks_post_outcome_leakage` |
| A-01 | P1 | Comparar duas janelas completas e reconciliar efeitos | `test_revenue_decomposition_reconciles_known_example` |
| A-02 | P1 | Rejeitar modelo de reembolso sem sinal | registry `rejected_no_signal` |
| A-03 | P1 | Adicionar saturação e incerteza aos cenários | `test_scenario_is_reproducible_bounded_and_saturating` |
| A-04 | P1 | Tratar censoring em coortes | `test_kaplan_meier_handles_censoring_and_is_monotonic` |

## Backlog futuro

| ID | Prioridade | Entrega | Critério de aceite |
|---|---|---|---|
| M-01 | P2 | OIDC e autorização por claims | teste de token expirado e cross-tenant |
| M-02 | P2 | PostgreSQL efêmero no CI | `dbt build` e RLS dinâmico aprovados |
| M-03 | P2 | Interface 100% semântica | nenhuma leitura direta de raw/processed |
| M-04 | P2 | Drift e champion/challenger | PSI, alerta e rollback testados |
| M-05 | P2 | Promoção atômica multi-fonte | teste de interrupção sem publicação parcial |
| M-06 | P2 | Gate de cobertura | limiar definido por risco, não por número decorativo |
| L-01 | P3 | Observabilidade e rotação | métricas, traces, logs e retenção |
