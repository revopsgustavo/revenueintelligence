# Customer Success e Pós-Venda Intelligence

## Escopo

O módulo cobre compra, onboarding, ativação, adoção, engajamento, valor, suporte, retenção, renovação, expansão, reativação e churn. Ele apoia decisão; não opera carteiras nem envia contatos.

## Contratos sintéticos

Os arquivos `customer_accounts`, `cs_owners`, `onboarding`, `cs_product_usage`, `cs_activities`, `support_events`, `health_score_history`, `renewals`, `cs_expansions`, `churn_events` e `reactivations` simulam contratos de CSP, CRM, LMS, suporte e billing. Todos usam clientes fictícios e `tenant_id` na conta.

## Ativação, adoção e estágio

Ativação ocorre quando o primeiro evento de valor acontece em até 14 dias. A adoção é:

```text
30% recência + 25% frequência + 25% profundidade + 20% amplitude
```

O estágio é derivado com precedência verificável: churn, reativação, expansão, renovação, renovação próxima, risco, saudável, adoção, ativação, onboarding e novo cliente. Não depende de uma coluna manual do CRM.

## Health score

```text
20% adoção
+ 15% engajamento
+ 15% onboarding
+ 15% suporte
+ 10% satisfação
+ 10% pagamento
+ 10% relacionamento
+ 5% resultado
```

Faixas configuráveis: 80–100 saudável; 60–79 atenção; 40–59 risco; abaixo de 40 risco crítico. Os pesos são premissas iniciais de governança, não uma verdade estatística. Sua validade deve ser confrontada com churn, renovação, expansão, inadimplência e redução de uso.

## Renovação e expansão

A probabilidade de renovação é uma regra transparente baseada em health, adoção, relacionamento, pagamento e satisfação. O expansion propensity combina uso, proximidade do limite, satisfação, crescimento e saúde; contas com health abaixo de 40 recebem zero para evitar pressão comercial inadequada.

## Suporte e custo de servir

Textos sintéticos são classificados por palavras-chave em reclamação, dúvida, solicitação, falha técnica, financeiro, risco de churn e expansão. O custo de servir soma onboarding, CS, suporte, infraestrutura variável e operação atribuível. Customer Contribution desconta aquisição, custo de servir e custo variável.

## Capacidade

Capacidade segura usa 80% das horas nominais. A necessidade combina atividades observadas e 0,8 hora por conta ativa. O modelo expõe horas requeridas, horas seguras, utilização, sobrecarga, déficit de contas e headcount equivalente.

## Limitações e validação

As relações são sintéticas e associativas. Nenhuma causa raiz é afirmada. Pesos, limiares e custos precisam de calibração em produção. Intervenções devem ser avaliadas por holdout equivalente, com renovação, margem e satisfação como guardrails.
