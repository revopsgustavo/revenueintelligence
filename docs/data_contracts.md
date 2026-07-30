# Contratos de dados e ingestão

## Metadados obrigatórios

Cada registro ingerido recebe:

- `source_system`;
- `source_record_id`;
- `ingested_at`;
- `batch_id`;
- `schema_version`;
- `payload_hash`;
- timestamp de atualização definido pelo contrato.

`src/ingestion.py` valida campos, chave nula, duplicidade no lote e schema drift incompatível. O merge preserva a versão mais recente pelo timestamp do contrato. Reprocessar o mesmo `batch_id` é idempotente.

## Fontes implementadas

| Fonte | Chave | Watermark | Destino |
|---|---|---|---|
| CRM leads | `lead_id` | `created_at` | `data/raw/crm_leads.csv` |
| Checkout | `enrollment_id` | `enrollment_date` | `data/raw/checkout_orders.csv` |
| Produto | `student_id` | `enrollment_date` | `data/raw/product_students.csv` |
| Suporte | `ticket_id` | `opened_at` | `data/raw/support_tickets.csv` |

Execuções são registradas em `data/audit/ingestion_runs.jsonl`. O runner é local e não chama APIs externas.

## Falhas e reprocessamento

- schema incompatível: lote rejeitado antes de escrita;
- chave nula ou duplicada: lote rejeitado;
- evento tardio: substitui o registro quando `updated_at` é posterior;
- lote repetido: não duplica a chave;
- falha de etapa: o pipeline encerra imediatamente e registra status.
