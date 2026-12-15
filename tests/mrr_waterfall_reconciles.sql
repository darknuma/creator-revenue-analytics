select month_start from {{ ref('fct_mrr_movements') }}
group by month_start
having
    abs(
        sum(mrr_usd - previous_mrr_usd)
        - sum(new_mrr + expansion_mrr + contraction_mrr + churn_mrr + reactivation_mrr)
    )
    > 0.000001
