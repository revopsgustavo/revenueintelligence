select
    tenant_id,
    date_trunc('month', recognition_date::timestamp) as revenue_month,
    sum(gross_revenue) as gross_revenue,
    sum(discount_amount) as discount_amount,
    sum(refund_amount) as refund_amount,
    sum(chargeback_amount) as chargeback_amount,
    sum(tax_amount) as tax_amount,
    sum(recognized_net_revenue) as recognized_net_revenue,
    sum(cash_received_net) as cash_received_net,
    sum(contribution_margin) as contribution_margin
from {{ source('raw', 'financial_ledger') }}
group by 1, 2
