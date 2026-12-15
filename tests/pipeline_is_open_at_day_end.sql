select p.pipeline_day_id from {{ ref('fct_pipeline_daily') }} as p
inner join {{ ref('fct_deals') }} as d on p.deal_id = d.deal_id
where
d.created_at >= (p.pipeline_date + interval 1 day)::timestamptz
or d.closed_at < (p.pipeline_date + interval 1 day)::timestamptz
or p.stage in ('closed_won', 'closed_lost')
