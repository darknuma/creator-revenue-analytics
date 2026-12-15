select o.order_id from {{ ref('stg_commerce__orders') }} as o
inner join {{ source('commerce', 'orders') }} as r on o.order_id = r.order_id
where r._loaded_at::timestamp > o._loaded_at
