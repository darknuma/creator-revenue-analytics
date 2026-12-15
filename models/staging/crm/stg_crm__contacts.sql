select
    contact_id,
    account_id,
    created_at::timestamptz as created_at,
    _loaded_at::timestamp as _loaded_at,
    trim(first_name) as first_name,
    trim(last_name) as last_name,
    nullif(lower(trim(email)), '') as email,
    lower(trim(lifecycle_stage)) as lifecycle_stage,
    nullif(trim(lead_source), '') as lead_source
from {{ source('crm', 'contacts') }}
