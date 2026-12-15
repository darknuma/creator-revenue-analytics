with stages as (
    select * from (
        values ('lead', 'qualified', 1), ('qualified', 'demo', 2),
        ('demo', 'proposal', 3), ('proposal', 'negotiation', 4), ('negotiation', 'closed_won', 5)
    ) as s (stage, next_stage, stage_rank)
),

first_visits as (
    select
        deal_id,
        stage,
        min(entered_at) as entered_at
    from {{ ref('int_deal_stage_spells') }}
    group by all
)

select
    d.segment,
    s.stage,
    s.next_stage,
    s.stage_rank,
    date_trunc('month', d.created_at)::date || ':' || d.segment || ':' || s.stage as funnel_id,
    date_trunc('month', d.created_at)::date as cohort_month,
    count(v.deal_id) as entered_deals,
    count(n.deal_id) filter (where n.entered_at >= v.entered_at) as converted_deals,
    count(n.deal_id) filter (where n.entered_at >= v.entered_at)::double
    / nullif(count(v.deal_id), 0) as conversion_rate
from {{ ref('fct_deals') }} as d cross join stages as s
left join first_visits as v on d.deal_id = v.deal_id and s.stage = v.stage
left join first_visits as n on d.deal_id = n.deal_id and s.next_stage = n.stage
group by all
