select distinct
    history_id::bigint as history_id,
    deal_id,
    changed_at::timestamptz as changed_at,
    _loaded_at::timestamp as _loaded_at,
    lower(trim(stage)) as stage
from {{ source('crm', 'deal_stage_history') }}
