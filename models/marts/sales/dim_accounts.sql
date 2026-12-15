select
    a.*,
    m.canonical_account_id,
    (
        select count(*) from {{ ref('int_accounts_deduped') }} as x
        where x.canonical_account_id = a.account_id
    ) as source_account_count
from {{ ref('stg_crm__accounts') }} as a
inner join {{ ref('int_accounts_deduped') }} as m on a.account_id = m.account_id
where a.account_id = m.canonical_account_id
