select m.customer_id from {{ ref('int_billing_customer_to_account') }} as m
inner join {{ ref('stg_billing__customers') }} as c on m.customer_id = c.customer_id
where
m.match_method = 'domain'
and c.email_domain in (
    'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'icloud.com', 'aol.com'
)
