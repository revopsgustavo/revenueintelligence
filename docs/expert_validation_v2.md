# Validação independente V2 — nível especialista

Data: 29/07/2026

## Veredito

O Revenue Intelligence Operating System atingiu **9,0/10 — nível especialista para case de portfólio local**.

A nota não significa prontidão imediata para produção regulada. Ela significa que o case demonstra, com código e testes executáveis, arquitetura, engenharia, governança financeira, identidade, atribuição, experimentação, forecast, lifecycle, segurança e decisão executiva em profundidade compatível com um profissional especialista.

## Evidências executadas

| Controle | Resultado |
|---|---|
| Pipeline integrado | 19/19 etapas |
| Duração | 135,2 segundos |
| Testes no Python 3.12 | 65 aprovados, zero skips |
| API | smoke test aprovado |
| Endpoint de saúde | `status=ok` |
| Receita retornada pela API | R$ 19.487.395,16 |
| dbt | parse completo aprovado |
| Docker Compose | configuração válida |
| Compilação Python | aprovada |
| Data Quality | 65 checks: 63 pass, 2 warn, zero falhas |
| Data Trust Score | 99,38/100 |
| Atribuição | 6/6 modelos reconciliados |
| Ledger financeiro | diferença zero |
| Identidade | 106.466 registros; zero falso match sintético |

## Remediações estruturais

### Engenharia e ingestão

`src/ingestion.py` implementa contrato, chave, schema version, watermark, payload hash, batch, idempotência, evento tardio e auditoria. Os testes provam rejeição de schema drift e ausência de duplicação no reprocessamento.

### Finanças

`src/financial_model.py` separa:

- receita bruta;
- desconto;
- valor faturado;
- pagamento;
- taxa;
- imposto;
- reembolso;
- chargeback;
- caixa recebido;
- receita reconhecida;
- comissão;
- custo variável;
- margem de contribuição.

Reconciliação:

- 10.174 pedidos;
- receita bruta: R$ 23.301.330,00;
- receita reconhecida líquida: R$ 19.487.395,16;
- caixa líquido: R$ 20.191.983,71;
- margem de contribuição: R$ 14.931.179,30;
- diferença de reconhecimento: R$ 0,00;
- diferença de contribuição: R$ 0,00.

### Identidade

`src/identity_resolution.py` usa normalização, hierarquia conservadora, SHA-256 estável, confiança, revisão manual e golden truth sintética.

- source records: 106.466;
- pessoas conhecidas: 96.788;
- cobertura: 100%;
- falsos clusters: zero;
- precisão proxy: 100%;
- reversibilidade: registrada.

Esses valores validam o mecanismo sobre a verdade sintética; não são alegados como performance em produção.

### Atribuição

`src/attribution.py` implementa first touch, last touch, last non-direct, linear, position-based e time decay. A janela é de 90 dias e touchpoints pós-conversão são excluídos.

Todos os modelos reconciliaram exatamente R$ 19.487.395,16. A interface informa que atribuição não comprova incrementalidade.

### Experimentação

`src/experimentation.py` calcula SRM, efeito absoluto e relativo, IC 95%, p-value, impacto e relevância econômica.

- onboarding: +7 p.p., significativo e relevante, impacto R$ 147.000;
- win-back: +1,33 p.p., inconclusivo;
- CTA: +0,5 p.p., significativo, mas abaixo do MDE econômico.

### Forecast

O backtest walk-forward compara quatro métodos:

| Modelo | WAPE |
|---|---:|
| Último valor | 37,73% |
| Média móvel 3 | 20,44% |
| Sazonal ingênuo | 15,28% |
| Sazonal escalado | **14,74%** |

O método selecionado supera todas as baselines cadastradas. O forecast publica MAE, RMSE, WAPE, bias, horizonte, premissa e intervalo.

### Data Trust

O score combina completude, unicidade, integridade referencial, reconciliação, atualidade e identidade. Qualquer falha crítica limita o score a 39, impedindo que médias escondam um problema material.

### Segurança

- tenant obrigatório na API;
- filtros fail-closed;
- fixture de dois tenants;
- guardrails de IA;
- políticas RLS versionadas;
- Docker não-root;
- segredos via ambiente;
- dados sintéticos.

### Produto

A página `Revenue Governance` consome a mesma camada semântica da API e reúne aquisição, atribuição, experimentação, Data Trust e forecast. Os antigos endpoints placeholders foram substituídos por contratos de domínio.

## Score de maturidade V2

| Dimensão | Nota |
|---|---:|
| Arquitetura | 9,1 |
| Dados | 9,2 |
| Ingestão | 9,0 |
| Modelagem | 9,0 |
| Qualidade | 9,2 |
| Identidade | 9,0 |
| Métricas | 9,1 |
| Finanças | 9,0 |
| Atribuição | 9,2 |
| Funil | 8,6 |
| Lifecycle | 9,0 |
| Estatística | 9,0 |
| Experimentação | 9,2 |
| Forecast | 9,0 |
| Capacidade | 8,7 |
| IA rule-based | 8,8 |
| API | 9,0 |
| Interface | 8,8 |
| Segurança | 8,9 |
| Testes | 9,2 |
| Documentação | 9,1 |
| Valor executivo | 9,2 |

Machine Learning passou a ser **aplicável após autorização explícita**. Foram validados três
modelos locais para churn em 365 dias, renovação e expansão; o candidato de reembolso foi
rejeitado por falta de sinal. Os modelos possuem fotografia
aos 30 dias, cortes temporais estritos de treino/validação/teste, baseline por prevalência,
calibração Platt, limiar definido na validação, métricas por segmento, explicabilidade global,
artefato versionado e SHA-256. As features proibidas documentam e testam a exclusão de campos
pós-desfecho. Os resultados são preditivos sobre dados sintéticos e não são apresentados como
causa raiz ou validade externa.

- Nota técnica: 9,0
- Nota analítica: 9,1
- Nota estratégica: 9,1
- **Nota geral: 9,0**

## Limitações residuais

- o daemon Docker/PostgreSQL não estava disponível; dbt fez parse completo, mas `dbt run` não foi executado;
- RLS foi versionado e testado estaticamente, não exercitado em PostgreSQL ativo;
- o dashboard legado ainda possui cálculos locais, embora a nova página de governança use a camada semântica;
- a IA permanece rule-based e não chama serviços externos;
- pesos heurísticos de CS precisam de calibração com dados reais;
- modelos de ML precisam de validação externa, monitoramento de drift e análise de vieses antes de qualquer operação real;
- os dados e resultados são inteiramente sintéticos.

Essas limitações impedem classificar o produto como referência de mercado 10/10, mas não invalidam a classificação especialista do case local.
