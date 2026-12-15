with totals as (
    select
        month_start,
        sum(mrr_usd) as closing,
        sum(previous_mrr_usd) as opening
    from {{ ref('fct_mrr_movements') }}
    group by month_start
)

select * from (select
    *,
    lag(closing) over (order by month_start) as prior_close
from totals)
where abs(opening - coalesce(prior_close, 0)) > 0.000001
