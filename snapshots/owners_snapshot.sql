{% snapshot owners_snapshot %}
{{ config(
    target_schema='snapshots', unique_key='owner_id', strategy='check',
    check_cols=['team', 'is_active'], invalidate_hard_deletes=true
) }}
select * from {{ ref('stg_crm__owners') }}
{% endsnapshot %}
