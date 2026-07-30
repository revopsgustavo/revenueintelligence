# Auditoria final

> Este documento registra a auditoria de entrega inicial. A auditoria independente mais recente, com achados, remediações e score rigoroso, está em `docs/structural_validation_report.md`. Em caso de divergência, o relatório estrutural prevalece.

## Escopo entregue

Pipeline sintético, camada de métricas, consultor rule-based, qualidade, relatórios, dashboard Streamlit, API FastAPI, infraestrutura Docker e documentação executiva.

## Avaliação de requisitos

- **Concluído:** dados sintéticos, reprodutibilidade, PT-BR, fórmulas testadas, API, dashboard, mock de IA, guardrails, Docker, testes e documentação essencial.
- **Parcialmente concluído:** dbt e PostgreSQL estão arquitetados, mas o fluxo padrão validado localmente usa CSV/SQLite.
- **Não concluído:** modelos de ML e MLflow, por restrição explícita do AGENTS.md; carga de centenas de milhares de eventos pode ser escalada por parâmetro, mas o perfil padrão prioriza execução local.

## Decisões técnicas

O case usa regras determinísticas para manter auditabilidade. Recomendações separam evidência, hipótese, risco e validação. Nenhuma causa raiz é afirmada.

## Validação

Executar:

```text
python src/generate_data.py
python src/consultant_gap_finder.py
python src/ai_consultant.py
python src/data_quality.py
python src/reports.py
python -m compileall src app api
python -m pytest
```

Resultado da execução local em 29/07/2026:

- 730 dias de dados sintéticos;
- 29.163 leads e 2.917 matrículas;
- 12 gaps consultivos gerados;
- 27 verificações de qualidade, sem falhas;
- 22 testes aprovados e 1 teste de API pulado por ausência de FastAPI no runtime mínimo;
- auditoria textual sem problemas;
- auditoria especialista: nota 10,0 e zero falhas críticas;
- `docker compose config --quiet` aprovado, com aviso não bloqueante de acesso ao arquivo global do Docker.

## Auditoria do módulo de Customer Success

Entregas concluídas:

- 2.917 contas e onboardings sintéticos;
- 13.188 registros de uso e histórico de health score;
- 5.872 tickets classificados por regras;
- 259 eventos de churn e 19 reativações;
- renovação, expansão, custo de servir e contribuição por cliente;
- estágio de lifecycle derivado de eventos;
- health score com pesos configuráveis, histórico, mudança, tendência, fatores e confiança;
- alertas financeiros e operacionais;
- capacidade com limite sustentável de 80%;
- dashboard multipage e AI Customer Success Analyst;
- endpoints controlados e testes das fórmulas.

Resultados sintéticos observados:

- 2.556 clientes ativos;
- MRR de R$ 514.321,54;
- GRR de 91,08% e NRR de 93,87%;
- logo churn de 8,88% e revenue churn de 8,92%;
- logo renewal rate de 69,87% e revenue renewal rate de 73,39%;
- R$ 196.079,42 de receita de expansão;
- R$ 2.116.687,50 de receita elegível em risco;
- health score médio de 73,57 e 307 contas em risco;
- 18 carteiras acima da capacidade sustentável no cenário sintético.

Os resultados são sinais de uma simulação e não demonstram causa. Os pesos de health, custos unitários, propensões e cenários devem ser calibrados e validados antes de qualquer uso real.
