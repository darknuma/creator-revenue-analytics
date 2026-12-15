with deduped as (
    select *
    from {{ ref('stg_crm__deal_stage_history') }}
    qualify
        row_number()
            over (partition by deal_id, changed_at order by _loaded_at desc, history_id desc)
        = 1
),

ordered as (
    select
        *,
        lag(stage) over (partition by deal_id order by changed_at, history_id) as prior_stage
    from deduped
),

changes as (
    select * from ordered
    where prior_stage is null or stage <> prior_stage
),

spells as (
    select
        history_id as stage_spell_id,
        deal_id,
        stage, {{ stage_rank('stage') }} as stage_rank,
        changed_at as entered_at,
        lead(changed_at) over (partition by deal_id order by changed_at, history_id) as exited_at
    from changes
)

select
    *,
    epoch(least(
        coalesce(exited_at, 'infinity'::timestamptz),
        ({{ as_of_date() }} + interval 1 day)::timestamptz
    ) - entered_at) / 86400.0 as days_in_stage
from spells
where entered_at < ({{ as_of_date() }} + interval 1 day)::timestamptz
