# Metodologia de atribuição

## Modelos

- first touch;
- last touch;
- last non-direct;
- linear;
- position-based 40/20/40;
- time decay exponencial.

Somente touchpoints dentro de 90 dias e anteriores ou iguais à conversão são elegíveis. A granularidade do fato é uma linha por pedido, modelo e touchpoint.

Para cada pedido, os pesos somam 1. Arredondamentos são compensados no último touchpoint. `attribution_reconciliation.csv` compara receita atribuída com receita reconhecida elegível para cada modelo.

## Interpretação

Atribuição distribui crédito histórico. Ela não mede incrementalidade e não demonstra causalidade. Decisões de realocação devem usar holdout, geo test ou experimento equivalente.
