{{ config(
    materialized='incremental', unique_key='order_id',
    incremental_strategy='delete+insert', on_schema_change='fail'
) }}

with changed as (
    select o.*
    from {{ ref('stg_commerce__orders') }} as o
    {% if is_incremental() %}
        left join {{ this }} as existing on o.order_id = existing.order_id
        where existing.order_id is null
            or o._loaded_at > existing._loaded_at
            or (o._loaded_at = existing._loaded_at
                and o.source_payload_hash <> existing.source_payload_hash)
    {% endif %}
)

select
    o.*,
    p.customer_id,
    f.usd_per_unit,
    case when o.status = 'refunded' then o.gross_cents else 0 end as refund_cents,
    case
        when o.status = 'completed' then o.gross_cents - o.platform_fee_cents
        else -o.platform_fee_cents
    end as net_revenue_cents,
    (case
        when o.status = 'completed' then o.gross_cents - o.platform_fee_cents
        else -o.platform_fee_cents
    end) / 100.0 * f.usd_per_unit as net_revenue_usd
from changed as o
left join {{ ref('stg_commerce__products') }} as p on o.product_id = p.product_id
left join {{ ref('int_fx_rates_daily') }} as f
    on cast(o.created_at as date) = f.rate_date and o.currency_code = f.currency_code
where cast(o.created_at as date) <= {{ as_of_date() }}
