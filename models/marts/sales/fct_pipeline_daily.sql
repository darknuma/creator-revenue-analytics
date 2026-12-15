with dates as (
    select
        day::date as pipeline_date,
        (day + interval 1 day)::timestamptz as cutoff
    from generate_series(date '2024-01-01', {{ as_of_date() }}, interval 1 day) as d (day)
)

select
    t.pipeline_date,
    d.deal_id,
    d.canonical_account_id,
    d.owner_id,
    d.segment,
    s.stage,
    s.stage_rank,
    d.is_amount_missing,
    d.deal_id || ':' || t.pipeline_date as pipeline_day_id,
    d.amount_local * f.usd_per_unit as amount_usd,
    case s.stage
        when 'lead' then 0.05 when 'qualified' then 0.15 when 'demo' then 0.30
        when 'proposal' then 0.50 when 'negotiation' then 0.70
    end as forecast_probability
from {{ ref('fct_deals') }} as d
inner join {{ ref('int_deal_stage_spells') }} as s on d.deal_id = s.deal_id
inner join dates as t
on
    s.entered_at < t.cutoff and (s.exited_at is null or s.exited_at >= t.cutoff)
    and d.created_at < t.cutoff and (d.closed_at is null or d.closed_at >= t.cutoff)
left join
{{ ref('int_fx_rates_daily') }} as f
on t.pipeline_date = f.rate_date and d.currency_code = f.currency_code
where s.stage not in ('closed_won', 'closed_lost')
