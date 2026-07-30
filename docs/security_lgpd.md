# Segurança, tenant e LGPD

## Controles executáveis

- cabeçalho `X-Tenant-ID` obrigatório na API;
- allowlist de tenant;
- filtros fail-closed em `src/tenant_security.py`;
- teste com fixture de dois tenants;
- `tenant_id` nos fatos financeiros e de atribuição;
- políticas PostgreSQL RLS em `dbt/migrations/001_row_level_security.sql`;
- bloqueio de DDL/DML, prompt injection básica e solicitação cross-tenant na IA;
- dados exclusivamente sintéticos;
- segredos somente por variáveis de ambiente.

## Controles necessários em produção

Autenticação, RBAC, gestão de chaves, criptografia gerenciada, DLP, consentimento, retenção, exclusão e revisão jurídica não são simulados como se fossem controles produtivos. A migration RLS precisa ser executada com papel proprietário e validada no banco real.
