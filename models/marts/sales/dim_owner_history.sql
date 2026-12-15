select
    dbt_scd_id as owner_version_id,
    owner_id,
    first_name,
    last_name,
    team,
    is_active,
    dbt_valid_from as valid_from,
    dbt_valid_to as valid_to
from {{ ref('owners_snapshot') }}
