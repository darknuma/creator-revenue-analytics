select
    account_id,
    first_value(account_id) over (
        partition by coalesce(domain, account_id) order by account_id
    ) as canonical_account_id
from {{ ref('stg_crm__accounts') }}
