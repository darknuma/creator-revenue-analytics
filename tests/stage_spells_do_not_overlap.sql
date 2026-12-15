select a.stage_spell_id from {{ ref('int_deal_stage_spells') }} as a
inner join
    {{ ref('int_deal_stage_spells') }} as b
    on a.deal_id = b.deal_id and a.stage_spell_id < b.stage_spell_id
where
    a.entered_at < coalesce(b.exited_at, 'infinity'::timestamptz)
    and b.entered_at < coalesce(a.exited_at, 'infinity'::timestamptz)
