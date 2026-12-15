select
    id as subscription_id,
    customer as customer_id,
    plan_id,
    plan_amount::bigint as plan_amount_cents,
    plan_interval,
    quantity::integer as quantity,
    status,
    to_timestamp(start_date::bigint) as started_at,
    to_timestamp(nullif(ended_at, '')::bigint) as ended_at
from {{ source('billing', 'subscriptions') }}
