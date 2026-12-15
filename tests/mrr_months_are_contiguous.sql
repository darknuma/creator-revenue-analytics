select * from (
    select
        customer_id,
        month_start,
        lag(month_start) over (partition by customer_id order by month_start) as previous_month
    from {{ ref('fct_mrr_monthly') }}
)
where previous_month is not null and month_start <> previous_month + interval 1 month
