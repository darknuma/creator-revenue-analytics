select
    owner_id::integer as owner_id,
    fiscal_year::integer as fiscal_year,
    fiscal_quarter::integer as fiscal_quarter,
    bookings_target_usd::decimal(18, 2) as bookings_target_usd,
    owner_id || ':' || fiscal_year || ':' || fiscal_quarter as target_id
from {{ source('reference', 'sales_targets') }}
