with domains as (
    select
        a.domain,
        min(m.canonical_account_id) as canonical_account_id
    from {{ ref('stg_crm__accounts') }} as a
    inner join {{ ref('int_accounts_deduped') }} as m on a.account_id = m.account_id
where
    a.domain not in (
        'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'icloud.com', 'aol.com'
    )
group by a.domain
having count(distinct m.canonical_account_id) = 1
)

select
c.customer_id,
coalesce(m.canonical_account_id, d.canonical_account_id) as canonical_account_id,
case
    when m.canonical_account_id is not null then 'metadata'
    when d.canonical_account_id is not null then 'domain' else 'unmatched'
end as match_method,
c.metadata_crm_account_id is not null and m.account_id is null as invalid_metadata,
m.canonical_account_id is not null and d.canonical_account_id is not null
and m.canonical_account_id <> d.canonical_account_id as metadata_domain_conflict
from {{ ref('stg_billing__customers') }} as c
left join {{ ref('int_accounts_deduped') }} as m on c.metadata_crm_account_id = m.account_id
left join domains as d on c.email_domain = d.domain
