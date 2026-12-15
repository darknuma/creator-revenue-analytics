with previous as (
    select
        *,
        coalesce(lag(mrr_usd) over (partition by customer_id order by month_start), 0)
            as previous_mrr_usd,
        coalesce(
            max(mrr_usd)
                over (partition by customer_id order by month_start rows between unbounded preceding and 1 preceding),
            0
        ) as historical_max_mrr
    from {{ ref('fct_mrr_monthly') }}
),

classified as (
    select
        *,
        mrr_usd - previous_mrr_usd as mrr_change_usd,
        case
            when mrr_usd > 0 and previous_mrr_usd = 0 and historical_max_mrr = 0 then 'new'
            when mrr_usd > 0 and previous_mrr_usd = 0 then 'reactivation'
            when mrr_usd = 0 and previous_mrr_usd > 0 then 'churn'
            when mrr_usd > previous_mrr_usd then 'expansion'
            when mrr_usd < previous_mrr_usd then 'contraction' else 'unchanged'
        end as movement_type
    from previous
)

select
    *,
    case when movement_type = 'new' then mrr_change_usd else 0 end as new_mrr,
    case when movement_type = 'reactivation' then mrr_change_usd else 0 end as reactivation_mrr,
    case when movement_type = 'expansion' then mrr_change_usd else 0 end as expansion_mrr,
    case when movement_type = 'contraction' then mrr_change_usd else 0 end as contraction_mrr,
    case when movement_type = 'churn' then mrr_change_usd else 0 end as churn_mrr,
    case when previous_mrr_usd > 0 then mrr_usd else 0 end as retained_mrr_usd
from classified
