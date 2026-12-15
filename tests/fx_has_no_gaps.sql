with expected as (
    select
        day::date as rate_date,
        currency_code
    from generate_series(date '2024-01-01', {{ as_of_date() }}, interval 1 day) as d (day)
    cross join (values ('USD'), ('GBP'), ('EUR')) as c (currency_code)
)

select e.*
from expected as e
left join
    {{ ref('int_fx_rates_daily') }} as f
    on e.rate_date = f.rate_date and e.currency_code = f.currency_code
where f.usd_per_unit is null
