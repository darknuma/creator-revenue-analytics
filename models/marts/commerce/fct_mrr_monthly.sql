with months as (
    select
        month::date as month_start,
        (month + interval 1 month)::timestamptz as cutoff,
        last_day(month)::date as month_end
    from
        generate_series(
            date '2024-01-01', date_trunc('month', {{ as_of_date() }})::date, interval 1 month
        ) as m (month)
    where last_day(month) <= {{ as_of_date() }}
)

select
    c.customer_id,
    m.month_start,
    m.month_end,
    c.currency_code,
    c.customer_id || ':' || m.month_start as customer_month_id,
    coalesce(sum(
        s.plan_amount_cents * s.quantity / 100.0
        / case when s.plan_interval = 'year' then 12 else 1 end
    ), 0) as mrr_local,
    coalesce(sum(
        s.plan_amount_cents * s.quantity / 100.0
        / case when s.plan_interval = 'year' then 12 else 1 end
    ), 0) * f.usd_per_unit as mrr_usd
from {{ ref('stg_billing__customers') }} as c
inner join months as m on c.created_at < m.cutoff
left join {{ ref('stg_billing__subscriptions') }} as s
    on
        c.customer_id = s.customer_id and m.cutoff > s.started_at
        and (s.ended_at is null or m.cutoff <= s.ended_at)
left join
    {{ ref('int_fx_rates_daily') }} as f
    on m.month_end = f.rate_date and c.currency_code = f.currency_code
group by c.customer_id, m.month_start, m.month_end, c.currency_code, f.usd_per_unit
