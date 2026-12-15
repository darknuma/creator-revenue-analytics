select
    id as invoice_id,
    customer as customer_id,
    subscription as subscription_id,
    amount_due::bigint as amount_due_cents,
    amount_paid::bigint as amount_paid_cents,
    status,
    upper(currency) as currency_code,
    to_timestamp(created::bigint) as created_at
from {{ source('billing', 'invoices') }}
