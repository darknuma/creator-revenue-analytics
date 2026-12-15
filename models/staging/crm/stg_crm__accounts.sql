select
    account_id,
    segment,
    country,
    owner_id::integer as owner_id,
    created_at::timestamptz as created_at,
    _loaded_at::timestamp as _loaded_at,
    trim(name) as account_name,
    nullif(regexp_replace(lower(trim(domain)), '^www\.', ''), '') as domain
from {{ source('crm', 'accounts') }}
