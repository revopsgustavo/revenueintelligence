# Catálogo oficial de métricas

| Métrica | Fórmula | Granularidade | Observação |
|---|---|---|---|
| Receita líquida | bruta − descontos − reembolsos − chargebacks − impostos | pedido/período | Reconciliação financeira |
| Margem de contribuição | receita líquida − custos variáveis | pedido/período | Não inclui custo fixo |
| CAC blended | investimento total / novos clientes | coorte/período | Denominador exclui recorrentes |
| LTV/CAC | LTV / CAC | coorte/canal | LTV deve declarar horizonte |
| Payback | CAC / contribuição mensal | coorte | Expresso em meses |
| GRR | (MRR inicial − contração − churn) / MRR inicial | coorte/mês | Não inclui expansão |
| NRR | (MRR inicial + expansão − contração − churn) / MRR inicial | coorte/mês | Inclui expansão |
| Contribution ROAS | margem atribuída / investimento | campanha/canal | Não equivale a causalidade |

Divisões por zero retornam zero e devem ser acompanhadas de alerta de cobertura.

## Customer Success

| Métrica | Fórmula | Uso |
|---|---|---|
| Onboarding completion rate | concluídos / iniciados | Efetividade de implantação |
| Activation rate | ativados / elegíveis | Primeiro valor |
| Adoption score | 30% recência + 25% frequência + 25% profundidade + 20% amplitude | Uso composto |
| Logo renewal rate | contratos renovados / elegíveis | Retenção de clientes |
| Revenue renewal rate | valor renovado / valor elegível | Retenção financeira |
| Logo churn | clientes perdidos / base | Perda de logos |
| Revenue churn | MRR perdido / MRR inicial | Perda financeira |
| Cost to Serve | onboarding + CS + suporte + infraestrutura + operação | Eficiência da carteira |
| Customer Contribution | receita − CAC − cost to serve − custos variáveis | Rentabilidade |
| Utilização de CS | horas necessárias / 80% das horas disponíveis | Capacidade sustentável |
