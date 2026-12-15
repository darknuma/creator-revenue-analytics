with pipeline as (
    select
        pipeline_date,
        coalesce(owner_id, -1) as owner_id,
        sum(amount_usd) as open_pipeline_usd,
        sum(amount_usd * forecast_probability) as weighted_pipeline_usd
    from {{ ref('fct_pipeline_daily') }}
    group by all
),

dates as (
    select day::date as pipeline_date
    from generate_series(date '2024-01-01', {{ as_of_date() }}, interval 1 day) as d (day)
),

owners as (
    select owner_id from {{ ref('dim_owners') }}
    union
    select -1
),

base as (
    select
        d.pipeline_date,
        o.owner_id,
        t.bookings_target_usd,
        coalesce(p.open_pipeline_usd, 0) as open_pipeline_usd,
        coalesce(p.weighted_pipeline_usd, 0) as weighted_pipeline_usd,
        coalesce(sum(b.amount_usd), 0) as won_to_date_usd
    from dates as d cross join owners as o
    left join pipeline as p using (pipeline_date, owner_id)
    left join {{ ref('stg_reference__sales_targets') }} as t
        on
            o.owner_id = t.owner_id and year(d.pipeline_date) = t.fiscal_year
            and quarter(d.pipeline_date) = t.fiscal_quarter
    left join {{ ref('fct_deals') }} as b
        on
            coalesce(b.owner_id, -1) = o.owner_id
            and b.deal_stage = 'closed_won' and (b.closed_at)::date <= d.pipeline_date
            and date_trunc('quarter', b.closed_at)::date
            = date_trunc('quarter', d.pipeline_date)::date
    group by all
)

select
    *,
    pipeline_date || ':' || owner_id as coverage_id,
    case
        when bookings_target_usd is not null then greatest(bookings_target_usd - won_to_date_usd, 0)
    end as remaining_target_usd,
    case when bookings_target_usd is not null then open_pipeline_usd else 0 end
        as targeted_pipeline_usd,
    targeted_pipeline_usd / nullif(remaining_target_usd, 0) as pipeline_coverage,
    won_to_date_usd + weighted_pipeline_usd as forecast_bookings_usd
from base
