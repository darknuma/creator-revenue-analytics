# Generator audit after Level 0

The first profile was completed before opening `scripts/generate_data.py`. I count 11 explicit planted problem families in the generator: backwards visits, late history, stage casing, repeated history deliveries, missing won amounts, formatted amounts, soft deletes, sparse metadata, annual billing amounts, mixed order timestamps, and webhook redeliveries, plus the additional account/contact duplicates and FX weekends described in comments. The profile found 10 of those 11 families; it did not separately measure late history. It also grouped the ISO variants and initially missed the `www.` account prefix. This is a stated counting convention, not an exact benchmark score.

Post-inspection checks below close those gaps.

## Account normalization including www

```sql
select count(*)-count(distinct regexp_replace(lower(trim(domain)), '^www\.', '')) as redundant_accounts from read_csv('data/raw/crm/accounts.csv',all_varchar=true);
```

['redundant_accounts']
[(60,)]

## History arriving at least three days late

```sql
select count(*) as late_deliveries, count(distinct history_id) as late_events from read_csv('data/raw/crm/deal_stage_history.csv',all_varchar=true) where _loaded_at::timestamp - changed_at::timestamptz >= interval 3 day;
```

['late_deliveries', 'late_events']
[(298, 295)]

## Three commerce timestamp representations

```sql
select case when ends_with(created_at,'+00:00') then 'ISO UTC' when ends_with(created_at,'-05:00') then 'ISO offset -05:00' else 'naive UTC' end as format, count(*) as deliveries from read_csv('data/raw/commerce/orders.csv',all_varchar=true) group by 1;
```

['format', 'deliveries']
[('ISO offset -05:00', 4137), ('naive UTC', 7977), ('ISO UTC', 28292)]

## Billing matching coverage

```sql
select count(*) as total, count(metadata_crm_account_id) as with_metadata, round(100.0*count(metadata_crm_account_id)/count(*),2) as metadata_pct from read_csv('data/raw/billing/customers.csv',all_varchar=true);
```

['total', 'with_metadata', 'metadata_pct']
[(2954, 198, 6.7)]
