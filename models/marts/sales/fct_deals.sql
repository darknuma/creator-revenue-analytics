with visits as (
    select
        *,
        lag(stage_rank) over (partition by deal_id order by entered_at) as prior_rank
    from {{ ref('int_deal_stage_spells') }}
),

history as (
    select
        deal_id,
        max(stage_rank) as furthest_stage_rank,
        bool_or(stage_rank > 0 and stage_rank < prior_rank) as ever_went_backwards
    from visits
    group by deal_id
)

select
    d.*,
    m.canonical_account_id,
    a.segment,
    h.furthest_stage_rank,
    d.amount_local * f.usd_per_unit as amount_usd,
    d.amount_local is null as is_amount_missing,
    epoch(d.closed_at - d.created_at) / 86400.0 as days_to_close,
    case h.furthest_stage_rank
        when 1 then 'lead' when 2 then 'qualified' when 3 then 'demo'
        when 4 then 'proposal' when 5 then 'negotiation' when 6 then 'closed_won'
    end as furthest_stage,
    coalesce(h.ever_went_backwards, false) as ever_went_backwards
from {{ ref('stg_crm__deals') }} as d
left join {{ ref('int_accounts_deduped') }} as m on d.account_id = m.account_id
left join {{ ref('dim_accounts') }} as a on m.canonical_account_id = a.account_id
left join history as h using (deal_id)
left join {{ ref('int_fx_rates_daily') }} as f
on
    f.rate_date = coalesce(cast(d.closed_at as date), {{ as_of_date() }})
    and d.currency_code = f.currency_code
where not d.is_deleted and cast(d.created_at as date) <= {{ as_of_date() }}
