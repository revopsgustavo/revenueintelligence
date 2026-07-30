# Metodologia de Machine Learning

O produto treina quatro candidatos supervisionados locais: risco de churn em 365 dias,
renovação, expansão e reembolso. Churn, renovação e expansão foram validados; reembolso foi
rejeitado por falta de sinal discriminatório e não deve orientar ação. Todos operam exclusivamente
sobre dados sintéticos; não afirmam causa raiz nem efeito incremental.

## Desenho temporal e prevenção de leakage

- A unidade é cliente-modelo e a fotografia ocorre 30 dias após o início do contrato.
- Features incluem contrato, aquisição, onboarding, ativação e primeiro registro de uso.
- Status final, estágio de ciclo de vida, datas/motivos de churn, resultado de renovação, expansão realizada e campos de propensão previamente calculados são proibidos.
- A divisão é cronológica: 60% treino, 20% validação e 20% teste. O teste permanece intocado até a avaliação final.
- O modelo é regressão logística com imputação, padronização, one-hot encoding e pesos balanceados.
- A calibração Platt é ajustada somente na validação. O limiar operacional maximiza F1 na validação.

## Evidências publicadas

`data/processed/model_registry.json` registra versão, períodos, features, SHA-256, baseline e métricas finais. `ml_segment_metrics.csv` mostra desempenho por segmento; `ml_explanations.csv` contém coeficientes globais; `ml_scores.csv` contém apenas scores do teste temporal.

As métricas principais são PR-AUC, ROC-AUC, Brier, precisão, recall, F1 e lift no top 10%. PR-AUC é comparada ao classificador-base pela prevalência. Diferenças entre segmentos devem ser validadas antes de uso operacional e monitoradas após qualquer mudança de dados.

## Limitações e operação

Os padrões foram deliberadamente sintetizados e podem ser mais estáveis que dados reais. Portanto, os artefatos demonstram engenharia, avaliação e governança, não validade externa. Implantação real exigiria consentimento, avaliação de vieses, monitoramento de drift, champion/challenger, política de rollback e validação de impacto por experimento controlado.
