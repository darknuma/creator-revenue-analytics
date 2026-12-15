with bookings as (
    select
        owner_id,
        year(closed_at) as fiscal_year,
        quarter(closed_at) as fiscal_quarter,
        sum(amount_usd) as closed_won_usd,
        count(*) as won_deals,
        count(*) filter (where is_amount_missing) as unvalued_won_deals
    from
        {{ ref('fct_deals') }}
    where
        deal_stage = 'closed_won'
        and cast(closed_at as date) <= {{ as_of_date() }}
    group by all
)

select
    t.bookings_target_usd,
    coalesce(t.owner_id, b.owner_id, -1) || ':' || coalesce(t.fiscal_year, b.fiscal_year)
    || ':' || coalesce(t.fiscal_quarter, b.fiscal_quarter) as attainment_id,
    coalesce(t.owner_id, b.owner_id) as owner_id,
    coalesce(t.fiscal_year, b.fiscal_year) as fiscal_year,
    coalesce(t.fiscal_quarter, b.fiscal_quarter) as fiscal_quarter,
    coalesce(b.closed_won_usd, 0) as closed_won_usd,
    coalesce(b.won_deals, 0) as won_deals,
    coalesce(b.unvalued_won_deals, 0) as unvalued_won_deals,
    b.closed_won_usd / nullif(t.bookings_target_usd, 0) as attainment_rate
from {{ ref('stg_reference__sales_targets') }} as t
full outer join
    bookings as b
    on t.owner_id = b.owner_id and t.fiscal_year = b.fiscal_year and t.fiscal_quarter = b.fiscal_quarter
