select deal_id from {{ ref('fct_deals') }}
where amount_local is not null and amount_usd is null
