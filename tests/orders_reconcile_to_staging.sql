select s.order_id from {{ ref('stg_commerce__orders') }} as s
full outer join {{ ref('fct_orders') }} as f on s.order_id = f.order_id
where
(s.created_at::date <= {{ as_of_date() }} or s.order_id is null)
and (
    s.order_id is null or f.order_id is null or s._loaded_at <> f._loaded_at
    or s.status <> f.status or s.gross_cents <> f.gross_cents
)
