with won as (
    select
        *,
        lead(closed_at)
            over (partition by canonical_account_id order by closed_at, deal_id)
            as next_won_at
    from {{ ref('fct_deals') }}
    where deal_stage = 'closed_won'
),

first_billing as (
    select
        m.canonical_account_id,
        min(i.created_at) as first_invoice_at
    from {{ ref('stg_billing__invoices') }} as i
    inner join {{ ref('int_billing_customer_to_account') }} as m on i.customer_id = m.customer_id
group by m.canonical_account_id
)

select
d.deal_id,
d.canonical_account_id,
d.amount_usd as crm_amount_usd,
d.closed_at,
count(distinct m.customer_id) as matched_customers,
min(fb.first_invoice_at) as account_first_invoice_at,
count(i.invoice_id) as attributed_invoice_count,
sum(
    case
        when
            i.status in ('paid', 'uncollectible')
            then i.amount_due_cents / 100.0 * f.usd_per_unit
        else 0
    end
) as first_year_billed_usd,
sum(case when i.status = 'paid' then i.amount_paid_cents / 100.0 * f.usd_per_unit else 0 end)
    as first_year_collected_usd,
first_year_billed_usd - d.amount_usd as billed_minus_crm_usd,
cast(d.closed_at + interval 1 year as date) <= {{ as_of_date() }} as has_complete_year,
'account_post_close_until_next_win' as attribution_method
from won as d
left join
{{ ref('int_billing_customer_to_account') }} as m
on d.canonical_account_id = m.canonical_account_id
left join first_billing as fb on d.canonical_account_id = fb.canonical_account_id
left join {{ ref('stg_billing__invoices') }} as i
on
    m.customer_id = i.customer_id
    and d.closed_at <= i.created_at and i.created_at < d.closed_at + interval 1 year
    and (d.next_won_at is null or d.next_won_at > i.created_at)
    and cast(i.created_at as date) <= {{ as_of_date() }}
left join
{{ ref('int_fx_rates_daily') }} as f
on cast(i.created_at as date) = f.rate_date and i.currency_code = f.currency_code
group by d.deal_id, d.canonical_account_id, d.amount_usd, d.closed_at
