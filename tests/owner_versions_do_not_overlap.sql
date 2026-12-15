select a.owner_version_id
from {{ ref('dim_owner_history') }} as a
inner join {{ ref('dim_owner_history') }} as b
    on a.owner_id = b.owner_id and a.owner_version_id < b.owner_version_id
where a.valid_from < coalesce(b.valid_to, 'infinity'::timestamptz)
    and b.valid_from < coalesce(a.valid_to, 'infinity'::timestamptz)
