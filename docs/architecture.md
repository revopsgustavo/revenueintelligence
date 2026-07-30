# Arquitetura

```mermaid
flowchart LR
    S["Fontes sintéticas"] --> P["Pipeline Python"]
    P --> R["Camada raw"]
    R --> Q["Qualidade e reconciliação"]
    Q --> C["Camada semântica"]
    C --> A["FastAPI"]
    C --> D["Streamlit"]
    C --> I["Consultor rule-based"]
    A --> O["Decisão executiva"]
    D --> O
    I --> O
```

O identificador `tenant_id` é obrigatório nos contratos de produção. PII é minimizada e mascarada na apresentação. O adaptador de IA não recebe SQL livre: somente ferramentas analíticas permitidas, com leitura limitada e sem DDL/DML.

## Arquitetura executável atual

```mermaid
flowchart LR
    SYN["Gerador sintético"] --> ING["Ingestão contratual"]
    ING --> RAW["Raw com hash e batch"]
    SYN --> FIN["Ledger financeiro"]
    SYN --> ID["Identity resolution"]
    FIN --> ATTR["Atribuição reconciliada"]
    RAW --> DQ["Qualidade"]
    FIN --> DQ
    ID --> DQ
    ATTR --> DQ
    DQ --> TRUST["Data Trust Score"]
    FIN --> SEM["Serviço semântico"]
    ATTR --> SEM
    TRUST --> SEM
    SEM --> API["FastAPI"]
    SEM --> UI["Streamlit"]
```

O pipeline fail-fast registra duração, stdout, stderr e status de cada etapa em `pipeline_audit.json`.

## Automação

Em produção, um workflow n8n agenda ingestão, recebe webhooks, chama o job incremental, aguarda verificações e envia alerta. No case, o mesmo contrato é simulado pelos comandos do `Makefile`, preservando batch, status e contagem.

## Segurança

Segredos entram por ambiente, logs não incluem PII, e o PostgreSQL deve ativar Row-Level Security por `tenant_id`. O dashboard trabalha apenas com agregados. Exclusão, retenção e consentimento são responsabilidades documentadas, não alegadas como controles produtivos completos.
