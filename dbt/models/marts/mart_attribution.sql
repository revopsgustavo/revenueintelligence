select
    tenant_id,
    model,
    channel,
    sum(attributed_revenue) as attributed_revenue
from {{ source('raw', 'revenue_attribution') }}
group by 1, 2, 3
