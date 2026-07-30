select
    *,
    'lumina_br'::text as tenant_id
from {{ source('raw', 'enrollments') }}
