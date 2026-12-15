{% snapshot deals_snapshot %}
{{ config(target_schema='snapshots', unique_key='deal_id', strategy='check',
    check_cols=['account_id', 'owner_id', 'deal_stage', 'amount_local', 'currency_code', 'is_deleted', 'closed_at'],
    invalidate_hard_deletes=true) }}
    select * from {{ ref('stg_crm__deals') }}
{% endsnapshot %}
