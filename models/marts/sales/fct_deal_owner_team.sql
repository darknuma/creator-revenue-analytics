select
    d.deal_id,
    d.owner_id,
    d.closed_at,
    d.amount_usd,
    h.owner_version_id,
    h.team as team_at_close,
    h.owner_version_id is not null as has_observed_team_history
from {{ ref('fct_deals') }} as d
left join {{ ref('dim_owner_history') }} as h
    on d.owner_id = h.owner_id and d.closed_at >= h.valid_from
    and (h.valid_to is null or d.closed_at < h.valid_to)
