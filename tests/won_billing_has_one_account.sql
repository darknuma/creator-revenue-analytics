with candidate_activity as (
    select distinct
        d.deal_id,
        m.customer_id,
        d.canonical_account_id
    from {{ ref('fct_deals') }} as d
    inner join {{ ref('stg_billing__customers') }} as c
        on
            d.account_id = c.metadata_crm_account_id
            or (
                c.email_domain
                = (
                    select a.domain from {{ ref('dim_accounts') }} as a
                    where a.account_id = d.canonical_account_id
                )
                and c.email_domain not in (
                    'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'icloud.com', 'aol.com'
                )
            )
    inner join {{ ref('stg_billing__invoices') }} as i on c.customer_id = i.customer_id
    left join {{ ref('int_billing_customer_to_account') }} as m on c.customer_id = m.customer_id
    where d.deal_stage = 'closed_won'
)

select c.deal_id from candidate_activity as c
left join {{ ref('int_billing_customer_to_account') }} as m on c.customer_id = m.customer_id
group by c.deal_id, c.canonical_account_id
having
count(distinct m.canonical_account_id) <> 1 or min(m.canonical_account_id) <> c.canonical_account_id
