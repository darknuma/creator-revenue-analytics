with calendar as (
    select cast(day as date) as rate_date
    from generate_series(date '2024-01-01', {{ as_of_date() }}, interval 1 day) as d (day)
),

currencies as (
    select distinct currency_code from {{ ref('stg_reference__fx_rates') }}
    union
    select 'USD'
),

filled as (
    select
        d.rate_date,
        c.currency_code,
        case
            when c.currency_code = 'USD' then 1
            else last_value(f.usd_per_unit ignore nulls) over (
                partition by c.currency_code order by d.rate_date rows unbounded preceding
            )
        end as usd_per_unit
    from calendar as d cross join currencies as c
    left join {{ ref('stg_reference__fx_rates') }} as f using (rate_date, currency_code)
)

select
    *,
    rate_date || ':' || currency_code as fx_rate_id
from filled
