# Auditoria e validação estrutural independente

Data: 29/07/2026
Escopo: Revenue Intelligence Operating System, dados integralmente sintéticos.

## 1. Sumário executivo

O sistema é demonstrável em nível especialista local, mas não está pronto para produção regulada.
A auditoria não aceitou arquivos como evidência: executou 19 componentes do pipeline, 65 testes,
dbt parse, contratos HTTP via TestClient, reconciliações e casos manuais.

Foram encontrados e corrigidos dois bloqueadores: filtro temporal de API inoperante e risco de
leakage criado pelo próprio gerador sintético. Também foram corrigidos cenário linear, comparação
de períodos incompletos e documentação que alegava quatro modelos válidos. O modelo de reembolso
foi rejeitado por ROC-AUC inferior a 0,50; não será usado operacionalmente.

Riscos residuais principais: autenticação demonstrativa baseada em tenant header, RLS não
exercitada em PostgreSQL ativo, interface legada lendo CSV diretamente e ausência de medição
automatizada de cobertura e drift. Nenhum deles invalida os resultados locais, mas impede
classificação como referência ou produção.

## 2. Escopo auditado

Entradas executáveis:

- `scripts/run_pipeline.py`: orquestração fail-fast e auditoria de 19 etapas;
- `api/main.py`: FastAPI e contratos de domínio;
- `app/streamlit_app.py` e `app/pages/`: dashboard;
- `src/generate_data.py`: geração determinística;
- `src/financial_model.py`, `src/attribution.py`, `src/forecasting.py`,
  `src/experimentation.py`, `src/ml_models.py`, `src/revenue_decomposition.py`
  e `src/cohort_survival.py`: modelos analíticos;
- `dbt/`: staging, marts, testes e RLS versionada.

Comandos executados:

- pipeline: 19/19 etapas, 135,2 s;
- pytest: 65 aprovados, zero falhas e zero skips, 43,9 s;
- dbt 1.9.1: parse completo;
- Docker Compose: configuração válida;
- API: contratos e middleware exercitados por testes;
- auditorias textual e especialista;
- compilação Python.

Limitações ambientais: o daemon PostgreSQL/Docker não estava disponível para `dbt run`; a
instalação isolada usada para executar o processo HTTP do Streamlit expirou e o runtime antigo
estava corrompido. A aplicação foi compilada e seus contratos foram testados, mas o smoke HTTP
da interface não foi contabilizado como aprovado.

Arquitetura real:

```mermaid
flowchart LR
    S["Fontes sintéticas"] --> I["Ingestão contratada"]
    I --> R["CSV raw + auditoria"]
    S --> P["CSV processado + SQLite"]
    P --> F["Ledger e reconciliação"]
    P --> A["Atribuição, forecast, experimentos e ML"]
    P --> C["Customer Success"]
    F --> M["Camada semântica"]
    A --> M
    C --> M
    M --> API["FastAPI + tenant guard"]
    M --> UI["Revenue Governance"]
    P --> LEG["Dashboard legado"]
    P --> DBT["dbt/PostgreSQL opcional"]
```

A arquitetura documentada coincide nas camadas principais. A divergência é que o dashboard
legado ainda lê `data/processed/*.csv`, enquanto a página Revenue Governance usa
`src/semantic_service.py`.

## 3. Falhas críticas

Nenhuma falha crítica permaneceu após remediação.

| ID | Área | Falha encontrada | Evidência | Impacto | Correção |
|---|---|---|---|---|---|
| C-01 | API | Datas eram validadas, mas ignoradas | `api.main.metrics` chamava `executive_metrics()` sem parâmetros | Respostas incorretas por período | Filtros aplicados nas quatro populações; teste comparativo adicionado |
| C-02 | ML | Sinal de uso era sintetizado a partir do status final | `customer_success.generate_customer_success_data` condicionava uso a `active` | Leakage estrutural | Target passou a ser sorteado depois dos sinais iniciais e features de uso condicionadas foram removidas |

## 4. Falhas altas

Não restou falha alta que invalide a apresentação local.

| ID | Área | Falha encontrada | Evidência | Impacto | Correção |
|---|---|---|---|---|---|
| A-01 | Receita | Comparação ano-calendário usava 2026 parcial | primeira versão de `decompose_revenue` | Queda artificial | Janelas consecutivas de 365 dias e decomposição simétrica |
| A-02 | ML | Reembolso não possui poder discriminatório | ROC-AUC 0,488 no holdout | Priorização pior que acaso | Status `rejected_no_signal`; ação operacional bloqueada |
| A-03 | Cenários | Elasticidade linear fixa | versão anterior de `/scenario` | Superestimação em escala | Saturação logarítmica, 5.000 simulações, P10/P90 e seed |

## 5. Falhas médias

| ID | Área | Evidência | Impacto | Recomendação | Prioridade | Esforço | Teste |
|---|---|---|---|---|---|---|---|
| M-01 | Segurança | Tenant é um header permitido, sem IdP | Não autentica pessoa ou serviço | OIDC/API gateway | P2 | alto | integração de claims |
| M-02 | Banco | RLS apenas versionada | Isolamento SQL não exercitado | CI com PostgreSQL efêmero | P2 | médio | teste cross-tenant real |
| M-03 | Interface | `app/streamlit_app.py:load_data` lê CSV | Regra pode divergir | Migrar páginas legadas para serviço semântico | P2 | médio | golden contract |
| M-04 | ML | Registry não calcula drift temporal | Degradação não detectada | PSI e alertas por versão | P2 | médio | teste com distribuição deslocada |
| M-05 | Ingestão | Escrita CSV não é transação multi-fonte | Falha parcial entre fontes | staging + promoção atômica | P2 | médio | interrupção no lote |
| M-06 | Qualidade | Cobertura de código não medida | Lacunas não quantificadas | pytest-cov em CI | P2 | baixo | gate de cobertura |

## 6. Falhas baixas

- `build_project.py` é um scaffold histórico não usado pelo pipeline; arquivar.
- Há documentação histórica parcialmente duplicada; manter índice de documentos vigentes.
- Logs JSONL funcionam localmente, mas não possuem rotação.
- A API não oferece paginação por cursor; `limit` é suficiente apenas para demonstração.

## 7. Divergências entre documentação e código

- A afirmação “quatro modelos validados” foi substituída por três validados e um rejeitado.
- A IA permanece rule-based, mas reconhece que existem modelos preditivos separados.
- Docker e RLS são caminhos preparados; execução PostgreSQL não foi alegada.
- A interface nova usa camada semântica; o dashboard legado ainda não.

## 8. Métricas recalculadas

| Métrica | Resultado |
|---|---:|
| Leads | 96.788 |
| Pedidos/clientes | 10.174 |
| Receita bruta | R$ 23.301.330,00 |
| Receita reconhecida líquida | R$ 19.487.395,16 |
| Caixa líquido | R$ 20.191.983,71 |
| Margem de contribuição | R$ 14.931.179,30 |
| Diferença do ledger | R$ 0,00 |
| Data Trust Score | 99,4/100 |

Decomposição de duas janelas completas:

- volume de clientes: +R$ 2.931.128,68;
- ticket médio: −R$ 2.441.930,04;
- variação observada: +R$ 489.198,64;
- resíduo: R$ 0,00.

O teste `test_revenue_decomposition_reconciles_known_example` valida um caso manual.

## 9. Validação estatística

`src/experimentation.py` calcula SRM, efeito absoluto/relativo, IC 95%, p-value e relevância
econômica. Os testes distinguem resultado positivo relevante, inconclusivo e significativo
economicamente irrelevante. A interpretação é causal apenas dentro dos experimentos sintéticos
randomizados; atribuição, ML e diagnósticos são associativos ou preditivos.

`src/cohort_survival.py` implementa Kaplan–Meier com evento, duração, risco e censura. Foram
gerados 109 pontos e o teste conhecido garante sobrevivência monotônica.

## 10. Validação financeira

O ledger possui uma linha por pedido e fatos separados para pagamento, reembolso e chargeback.
Reconhecimento e contribuição reconciliam com diferença zero. `test_manual_financial_equation`
valida um exemplo pequeno; `test_revenue_is_not_duplicated_by_core_joins` bloqueia fanout.
ROAS não é descrito como lucro, e cenário não é misturado com realizado.

## 11. Validação de forecast

Backtest walk-forward compara último valor, média móvel de três períodos, sazonal ingênuo e
sazonal escalado. O selecionado foi `seasonal_scaled`, WAPE 14,74%, contra 15,28% do sazonal
ingênuo. São publicados MAE, RMSE, WAPE, bias e intervalo de 80%. É projeção, não meta.

## 12. Validação de IA

`mock_ai_answer` lê métricas da camada oficial e informa período, filtros, fontes, definições,
limitações e validação. O middleware bloqueia comandos destrutivos, prompt injection e tentativa
cross-tenant. A IA não executa SQL nem escreve dados. Falta integração real por decisão de
escopo, não por simulação disfarçada.

## 13. Validação de segurança

Há tenant obrigatório, allowlist, filtros fail-closed, teste com dois tenants, RLS versionada,
container não-root, `.env.example` e dados sintéticos. Não foram encontrados segredos ou PII
real. Autenticação forte, retenção automatizada e teste dinâmico de RLS permanecem necessários
para produção.

## 14. Validação de testes

- executados: 65;
- aprovados: 65;
- falhos: zero;
- skips: zero;
- tempo: 43,9 s;
- cobertura percentual: não medida, pois `coverage/pytest-cov` não está instalado.

Os testes incluem resultados conhecidos para finanças, decomposição, censura, cenário, leakage,
atribuição, reconciliação, forecast, identidade, IA e tenant.

## 15. Score de maturidade

| Dimensão | Nota |
|---|---:|
| Arquitetura | 9,0 |
| Dados | 9,1 |
| Ingestão | 8,6 |
| Modelagem | 9,0 |
| Qualidade | 9,1 |
| Identidade | 9,0 |
| Métricas | 9,0 |
| Finanças | 9,1 |
| Atribuição | 9,1 |
| Funil | 8,6 |
| Lifecycle | 9,0 |
| Estatística | 9,0 |
| Experimentação | 9,1 |
| Forecast | 9,0 |
| Capacidade | 8,7 |
| Machine learning | 8,8 |
| IA | 8,8 |
| API | 8,9 |
| Interface | 8,6 |
| Segurança | 8,5 |
| Testes | 9,0 |
| Documentação | 9,1 |
| Valor executivo | 9,2 |

- nota técnica: 8,9;
- nota analítica: 9,0;
- nota estratégica: 9,1;
- nota geral ponderada: **9,0**.

## 16. Plano de correção priorizado

- Prioridade 0 — concluída: filtro temporal e leakage sintético.
- Prioridade 1 — concluída: decomposição comparável, cenário não linear e rejeição do modelo sem sinal.
- Prioridade 2 — CI PostgreSQL/RLS, autenticação forte, migração integral da interface semântica,
  drift e cobertura.
- Prioridade 3 — observabilidade centralizada, cursor pagination e survival com IC Greenwood.

## 17. Veredito

**Nível especialista para case local sintético, nota 9,0/10.**

O veredito se sustenta em reconciliação financeira e de atribuição, identidade auditável,
forecast superior a baselines, três modelos sem leakage aprovados no holdout, rejeição explícita
do modelo ruim, experimentos metodologicamente diferenciados, incerteza de cenários, isolamento
fail-closed e 65 testes. Não é referência de mercado nem solução pronta para produção porque
autenticação, RLS dinâmica, drift, observabilidade e execução HTTP da interface ainda têm lacunas.
