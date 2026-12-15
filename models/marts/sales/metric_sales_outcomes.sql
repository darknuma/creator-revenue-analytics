select
    deal_id,
    closed_at::date as closed_date,
    segment,
    owner_id,
    days_to_close,
    1 as closed_count,
    case when deal_stage = 'closed_won' then 1 else 0 end as won_count
from {{ ref('fct_deals') }}
where deal_stage in ('closed_won', 'closed_lost') and closed_at::date <= {{ as_of_date() }}
