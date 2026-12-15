"""Profile raw data without consulting the generator; SQL evidence is reproducible."""
from pathlib import Path
import duckdb

con = duckdb.connect()
KEYS = {'owners':'owner_id','accounts':'account_id','contacts':'contact_id','deals':'deal_id','deal_stage_history':'history_id','customers':'id','subscriptions':'id','invoices':'id','products':'product_id','orders':'order_id','fx_rates':'rate_date, currency','sales_targets':'owner_id, fiscal_year, fiscal_quarter'}
GRAINS = {'owners':'CRM owner, including departed reps','accounts':'CRM account record (not necessarily a distinct company)','contacts':'CRM contact record (not necessarily a distinct person)','deals':'CRM opportunity, including soft deletions','deal_stage_history':'delivered stage-change event','customers':'billing customer','subscriptions':'subscription contract/version','invoices':'issued invoice','products':'creator product','orders':'order webhook delivery','fx_rates':'published currency/date rate','sales_targets':'rep/fiscal year/quarter target'}
lines=['# Raw data profile','', 'Observed before opening the generator. Re-run: `python scripts/profile_data.py`. All data is synthetic.','', '| Table | Rows | Grain | Candidate key | Extra rows on key |', '|---|---:|---|---|---:|']
for path in sorted(Path('data/raw').glob('*/*.csv')):
    name=path.stem
    con.execute(f"create view {name} as select * from read_csv('{path}', all_varchar=true)")
    n=con.execute(f'select count(*) from {name}').fetchall()[0][0]
    d=con.execute(f'select count(*) from (select {KEYS[name]} from {name} group by all)').fetchall()[0][0]
    lines.append(f'| {path.parent.name}.{name} | {n} | {GRAINS[name]} | {KEYS[name]} | {n-d} |')
queries = {
'Duplicate company domains': "select count(*) - count(distinct lower(trim(domain))) as extra_account_records from accounts",
'Duplicate normalized contact emails': "select count(*) - count(distinct lower(trim(email))) as extra_contact_records from contacts",
'Missing contact acquisition source': "select count(*) as missing_source from contacts where lead_source is null",
'Missing deal amount and owner': "select count(*) filter(where amount is null) as missing_amount, count(*) filter(where owner_id is null) as missing_owner from deals",
'Formatted amounts': "select count(*) as comma_amounts from deals where amount like '%,%'",
'Soft-deleted deals': "select count(*) as deleted from deals where is_deleted = 'true'",
'Inactive reps': "select count(*) as inactive from owners where is_active = 'false'",
'Stage casing and duplicate events': "select count(*) filter(where stage <> lower(trim(stage))) as mixed_case, count(*) - count(distinct history_id) as repeated_ids from deal_stage_history",
'Order redeliveries': "select count(*) - count(distinct order_id) as extra_deliveries from orders",
'Order timestamp formats': "select case when regexp_full_match(created_at, '[0-9]+') then 'epoch' when contains(created_at, 'T') then 'ISO' else 'other' end as format, count(*) as rows, min(created_at) as example from orders group by 1",
'Order status and currencies': "select status, currency, count(*) as rows from orders group by all order by 1,2",
'FX calendar gaps': "select count(*) as missing_currency_days from generate_series((select min(rate_date)::date from fx_rates),(select max(rate_date)::date from fx_rates), interval 1 day) d(day) cross join (select distinct currency from fx_rates) c left join fx_rates f on f.rate_date::date=d.day and f.currency=c.currency where f.currency is null",
'Billing key availability': "select count(*) as customers, count(metadata_crm_account_id) as metadata_available, count(*) filter(where split_part(email,'@',2) <> '') as email_domain_available, count(*) filter(where lower(split_part(email,'@',2)) in ('gmail.com','yahoo.com','hotmail.com','outlook.com')) as generic_email_domains from customers",
'Billing domain candidates': "select count(*) as customers_with_domain_candidate from customers c where exists(select 1 from accounts a where lower(trim(a.domain))=lower(split_part(c.email,'@',2)))",
'Subscription periods': "select plan_interval, status, count(*) as rows, count(*) filter(where ended_at is not null) as with_end_date from subscriptions group by all order by 1,2",
'Invoice collection risk': "select status, count(*) as invoices, sum(amount_due::bigint-amount_paid::bigint) as unpaid_cents from invoices group by 1",
'Stage revisits': "select count(*) as deal_stage_pairs_with_multiple_visits from (select deal_id,lower(trim(stage)),count(distinct changed_at) as visits from deal_stage_history group by 1,2 having visits>1)",
}
for title,sql in queries.items():
    rows=con.execute(sql).fetchall(); cols=[d[0] for d in con.description]
    lines += ['',f'## {title}','', '```sql',sql+';','```','', '| '+' | '.join(cols)+' |','|'+'|'.join(['---']*len(cols))+'|']
    lines += ['| '+' | '.join(map(str,r))+' |' for r in rows]
lines += ['', '## Ownership and treatment', '', 'Staging owns types, normalization and delivery deduplication. Intermediate models own identity resolution and temporal intervals. Marts own revenue definitions. Missing money remains NULL and is counted in quality flags; it is never silently converted into known zero revenue. Source primary keys have no missing values in this profile. Orders and stage history require deduplication before key assertions.', '', 'Metadata and normalized email domain are the two billing links. Metadata is authoritative only when it resolves to a real account. Generic domains must never establish company identity. Domain matching is a candidate match, not proof of attribution.']
Path('docs/data_profile.md').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))
