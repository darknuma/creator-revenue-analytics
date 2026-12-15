select
    id as customer_id,
    delinquent::boolean as is_delinquent,
    lower(trim(email)) as email,
    regexp_replace(lower(split_part(trim(email), '@', 2)), '^www\.', '') as email_domain,
    nullif(trim(metadata_crm_account_id), '') as metadata_crm_account_id,
    to_timestamp(created::bigint) as created_at,
    upper(currency) as currency_code
from {{ source('billing', 'customers') }}
