-- WORKED EXAMPLE. Read it, then write the other staging models in the same style.
-- Staging rules: one model per source table, rename, cast, light cleanup. No joins, no business logic.

with source as (

    select * from {{ source('crm', 'deals') }}

),

renamed as (

    select
        -- ids
        deal_id,
        account_id,
        nullif(trim(owner_id), '')::integer                       as owner_id,

        -- attributes
        deal_name,
        pipeline,
        lower(trim(stage))                                        as deal_stage,
        upper(trim(currency))                                     as currency_code,

        -- amounts: some rows arrive as '12,345.67', some are empty
        try_cast(replace(nullif(trim(amount), ''), ',', '') as decimal(18, 2))
                                                                  as amount_local,

        -- flags
        is_deleted::boolean                                       as is_deleted,

        -- timestamps (ISO-8601 with offset -> UTC timestamptz)
        created_at::timestamptz                                   as created_at,
        nullif(closed_at, '')::timestamptz                        as closed_at,
        _loaded_at::timestamp                                     as _loaded_at

    from source

)

select * from renamed
