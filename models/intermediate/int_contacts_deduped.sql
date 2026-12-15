select
    contact_id,
    account_id,
    first_value(contact_id) over (
        partition by coalesce(email, contact_id) order by contact_id
    ) as canonical_contact_id
from {{ ref('stg_crm__contacts') }}
