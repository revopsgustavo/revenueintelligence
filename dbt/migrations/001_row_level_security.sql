-- Executar com papel proprietário durante o deploy.
alter table if exists raw.financial_ledger enable row level security;
alter table if exists raw.revenue_attribution enable row level security;

drop policy if exists tenant_financial_ledger on raw.financial_ledger;
create policy tenant_financial_ledger on raw.financial_ledger
using (tenant_id = current_setting('app.tenant_id', true));

drop policy if exists tenant_revenue_attribution on raw.revenue_attribution;
create policy tenant_revenue_attribution on raw.revenue_attribution
using (tenant_id = current_setting('app.tenant_id', true));
