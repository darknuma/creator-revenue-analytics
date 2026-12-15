select
    rate_date::date as rate_date,
    usd_per_unit::decimal(18, 8) as usd_per_unit,
    rate_date || ':' || upper(currency) as fx_rate_id,
    upper(currency) as currency_code
from {{ source('reference', 'fx_rates') }}
