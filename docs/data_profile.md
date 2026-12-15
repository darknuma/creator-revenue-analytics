# Raw data profile

Observed before opening the generator. Re-run: `python scripts/profile_data.py`. All data is synthetic.

| Table | Rows | Grain | Candidate key | Extra rows on key |
|---|---:|---|---|---:|
| billing.customers | 2954 | billing customer | id | 0 |
| billing.invoices | 23756 | issued invoice | id | 0 |
| billing.subscriptions | 3776 | subscription contract/version | id | 0 |
| commerce.orders | 40406 | order webhook delivery | order_id | 406 |
| commerce.products | 2599 | creator product | product_id | 0 |
| crm.accounts | 1460 | CRM account record (not necessarily a distinct company) | account_id | 0 |
| crm.contacts | 3652 | CRM contact record (not necessarily a distinct person) | contact_id | 0 |
| crm.deal_stage_history | 9518 | delivered stage-change event | history_id | 152 |
| crm.deals | 2600 | CRM opportunity, including soft deletions | deal_id | 0 |
| crm.owners | 14 | CRM owner, including departed reps | owner_id | 0 |
| reference.fx_rates | 1480 | published currency/date rate | rate_date, currency | 0 |
| reference.sales_targets | 132 | rep/fiscal year/quarter target | owner_id, fiscal_year, fiscal_quarter | 0 |

## Duplicate company domains

```sql
select count(*) - count(distinct lower(trim(domain))) as extra_account_records from accounts;
```

| extra_account_records |
|---|
| 40 |

## Duplicate normalized contact emails

```sql
select count(*) - count(distinct lower(trim(email))) as extra_contact_records from contacts;
```

| extra_contact_records |
|---|
| 150 |

## Missing contact acquisition source

```sql
select count(*) as missing_source from contacts where lead_source is null;
```

| missing_source |
|---|
| 1094 |

## Missing deal amount and owner

```sql
select count(*) filter(where amount is null) as missing_amount, count(*) filter(where owner_id is null) as missing_owner from deals;
```

| missing_amount | missing_owner |
|---|---|
| 9 | 72 |

## Formatted amounts

```sql
select count(*) as comma_amounts from deals where amount like '%,%';
```

| comma_amounts |
|---|
| 110 |

## Soft-deleted deals

```sql
select count(*) as deleted from deals where is_deleted = 'true';
```

| deleted |
|---|
| 54 |

## Inactive reps

```sql
select count(*) as inactive from owners where is_active = 'false';
```

| inactive |
|---|
| 3 |

## Stage casing and duplicate events

```sql
select count(*) filter(where stage <> lower(trim(stage))) as mixed_case, count(*) - count(distinct history_id) as repeated_ids from deal_stage_history;
```

| mixed_case | repeated_ids |
|---|---|
| 180 | 152 |

## Order redeliveries

```sql
select count(*) - count(distinct order_id) as extra_deliveries from orders;
```

| extra_deliveries |
|---|
| 406 |

## Order timestamp formats

```sql
select case when regexp_full_match(created_at, '[0-9]+') then 'epoch' when contains(created_at, 'T') then 'ISO' else 'other' end as format, count(*) as rows, min(created_at) as example from orders group by 1;
```

| format | rows | example |
|---|---|---|
| ISO | 32429 | 2024-01-01T00:11:21+00:00 |
| other | 7977 | 2024-01-01 03:34:45 |

## Order status and currencies

```sql
select status, currency, count(*) as rows from orders group by all order by 1,2;
```

| status | currency | rows |
|---|---|---|
| completed | eur | 3994 |
| completed | gbp | 3812 |
| completed | usd | 30569 |
| disputed | eur | 41 |
| disputed | gbp | 44 |
| disputed | usd | 346 |
| refunded | eur | 149 |
| refunded | gbp | 152 |
| refunded | usd | 1299 |

## FX calendar gaps

```sql
select count(*) as missing_currency_days from generate_series((select min(rate_date)::date from fx_rates),(select max(rate_date)::date from fx_rates), interval 1 day) d(day) cross join (select distinct currency from fx_rates) c left join fx_rates f on f.rate_date::date=d.day and f.currency=c.currency where f.currency is null;
```

| missing_currency_days |
|---|
| 588 |

## Billing key availability

```sql
select count(*) as customers, count(metadata_crm_account_id) as metadata_available, count(*) filter(where split_part(email,'@',2) <> '') as email_domain_available, count(*) filter(where lower(split_part(email,'@',2)) in ('gmail.com','yahoo.com','hotmail.com','outlook.com')) as generic_email_domains from customers;
```

| customers | metadata_available | email_domain_available | generic_email_domains |
|---|---|---|---|
| 2954 | 198 | 2954 | 197 |

## Billing domain candidates

```sql
select count(*) as customers_with_domain_candidate from customers c where exists(select 1 from accounts a where lower(trim(a.domain))=lower(split_part(c.email,'@',2)));
```

| customers_with_domain_candidate |
|---|
| 257 |

## Subscription periods

```sql
select plan_interval, status, count(*) as rows, count(*) filter(where ended_at is not null) as with_end_date from subscriptions group by all order by 1,2;
```

| plan_interval | status | rows | with_end_date |
|---|---|---|---|
| month | active | 952 | 0 |
| month | canceled | 829 | 829 |
| month | past_due | 432 | 432 |
| year | active | 626 | 0 |
| year | canceled | 604 | 604 |
| year | past_due | 333 | 333 |

## Invoice collection risk

```sql
select status, count(*) as invoices, sum(amount_due::bigint-amount_paid::bigint) as unpaid_cents from invoices group by 1;
```

| status | invoices | unpaid_cents |
|---|---|---|
| paid | 21910 | 0 |
| void | 711 | 11162400 |
| refunded | 690 | 0 |
| uncollectible | 445 | 6570800 |

## Stage revisits

```sql
select count(*) as deal_stage_pairs_with_multiple_visits from (select deal_id,lower(trim(stage)),count(distinct changed_at) as visits from deal_stage_history group by 1,2 having visits>1);
```

| deal_stage_pairs_with_multiple_visits |
|---|
| 191 |

## Ownership and treatment

Staging owns types, normalization and delivery deduplication. Intermediate models own identity resolution and temporal intervals. Marts own revenue definitions. Missing money remains NULL and is counted in quality flags; it is never silently converted into known zero revenue. Source primary keys have no missing values in this profile. Orders and stage history require deduplication before key assertions.

Metadata and normalized email domain are the two billing links. Metadata is authoritative only when it resolves to a real account. Generic domains must never establish company identity. Domain matching is a candidate match, not proof of attribution.
