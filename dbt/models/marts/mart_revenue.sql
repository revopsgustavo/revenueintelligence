select
    tenant_id,
    date_trunc('month', enrollment_date::timestamp) as revenue_month,
    sum(net_revenue) as net_revenue,
    count(*) as orders
from {{ ref('stg_enrollments') }}
group by 1, 2
