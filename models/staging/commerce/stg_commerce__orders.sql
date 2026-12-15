with typed as (
    select
        order_id,
        product_id,
        gross_cents::bigint as gross_cents,
        platform_fee_cents::bigint as platform_fee_cents,
        created_at::timestamptz as created_at,
        _loaded_at::timestamp as _loaded_at,
        lower(trim(buyer_email)) as buyer_email,
        upper(currency) as currency_code,
        lower(status) as status
    from {{ source('commerce', 'orders') }}
)

select
    *,
    md5(to_json(typed)) as source_payload_hash
from typed
qualify row_number() over (
    partition by order_id order by _loaded_at desc, md5(to_json(typed)) desc
) = 1
