select
    owner_id::integer as owner_id,
    team,
    is_active::boolean as is_active,
    created_at::timestamptz as created_at,
    trim(first_name) as first_name,
    trim(last_name) as last_name,
    lower(trim(email)) as email
from {{ source('crm', 'owners') }}
