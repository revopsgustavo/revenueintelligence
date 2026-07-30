# Case executivo — Lumina Digital

## Contexto e problema

A Lumina Digital precisa reconciliar aquisição, conversão, receita e retenção sem otimizar apenas volume ou ROAS bruto. O sistema cria uma camada semântica única e traduz gaps em hipóteses testáveis com impacto financeiro.

## Metodologia

Dados sintéticos com semente fixa simulam campanhas, leads, CRM, matrículas, ativação, engajamento e expansão. Métricas são calculadas a partir dos arquivos processados. Associação é descrita como indício; causalidade requer experimento.

## Uso executivo

O cockpit contrasta realizado e meta, mostra CAC e LTV/CAC, e traz recomendações com evidência, confiança, esforço, risco, responsável e método de validação. O consultor rule-based evita recomendações genéricas.

## Decisões

1. Avaliar mídia por margem incremental com holdout.
2. Priorizar SLA comercial onde a receita potencial e o aging justificarem.
3. Tratar ativação e suporte como hipóteses de retenção, com desenho de validação.
4. Ajustar meta ou capacidade quando o cenário exigir mais volume do que a operação suporta.

## Riscos e próximos passos

Os principais riscos são cobertura de identidade, atribuição incompleta e interpretação causal indevida. Próximos passos: ativar contratos dbt/PostgreSQL, validar RLS, pré-registrar experimentos e substituir premissas sintéticas por contratos de dados aprovados.
