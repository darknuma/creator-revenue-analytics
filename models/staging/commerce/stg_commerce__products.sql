select
    product_id,
    creator_customer_id as customer_id,
    product_type,
    price_cents::bigint as price_cents,
    created_at::timestamptz as created_at
from {{ source('commerce', 'products') }}
