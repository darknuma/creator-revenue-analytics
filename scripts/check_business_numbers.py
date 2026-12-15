"""Independent raw CSV calculations plus reproducible business summaries."""
from pathlib import Path
from decimal import Decimal
from datetime import datetime, timezone, date
import csv, json, duckdb
ROOT=Path(__file__).resolve().parents[1]
def read(system, table):
 with (ROOT/f'data/raw/{system}/{table}.csv').open() as f:return list(csv.DictReader(f))
con=duckdb.connect(str(ROOT/'creator_revenue.duckdb'),read_only=True)
con.execute("set TimeZone='UTC'")
rates=read('reference','fx_rates')
def fx(currency,day):
 if currency.upper()=='USD':return Decimal(1)
 return Decimal(max((r for r in rates if r['currency']==currency.upper() and r['rate_date']<=day),key=lambda r:r['rate_date'])['usd_per_unit'])
deal=next(r for r in read('crm','deals') if r['stage']=='closed_won' and r['currency']=='EUR' and r['amount'] and r['is_deleted']=='false')
expected=Decimal(deal['amount'].replace(',',''))*fx(deal['currency'],deal['closed_at'][:10])
actual=con.execute('select amount_usd from marts.fct_deals where deal_id=?',[deal['deal_id']]).fetchall()[0][0]
assert abs(Decimal(str(actual))-expected)<Decimal('0.000001')
orders=read('commerce','orders'); chosen=next(r for r in orders if r['currency']=='gbp' and r['status']=='completed')
order=max((r for r in orders if r['order_id']==chosen['order_id']),key=lambda r:r['_loaded_at'])
order_day=datetime.fromisoformat(order['created_at']).replace(tzinfo=timezone.utc) if '+' not in order['created_at'] and 'T' not in order['created_at'] else datetime.fromisoformat(order['created_at']).astimezone(timezone.utc)
order_expected=(Decimal(order['gross_cents'])-Decimal(order['platform_fee_cents']))/100*fx(order['currency'],order_day.date().isoformat())
order_actual=con.execute('select net_revenue_usd from marts.fct_orders where order_id=?',[order['order_id']]).fetchall()[0][0]
assert abs(Decimal(str(order_actual))-order_expected)<Decimal('0.000001')
subs=read('billing','subscriptions');customers={r['id']:r for r in read('billing','customers')}
sub=next(r for r in subs if r['plan_interval']=='year' and int(r['quantity'])>1 and not r['ended_at'])
customer=customers[sub['customer']];cutoff=datetime(2026,11,1,tzinfo=timezone.utc).timestamp()
mrr_local=sum((Decimal(s['plan_amount'])*Decimal(s['quantity'])/100/(12 if s['plan_interval']=='year' else 1) for s in subs if s['customer']==sub['customer'] and int(s['start_date'])<cutoff and (not s['ended_at'] or int(s['ended_at'])>=cutoff)),Decimal(0))
mrr_expected=mrr_local*fx(customer['currency'],'2026-10-31')
mrr_actual=con.execute("select mrr_usd from marts.fct_mrr_monthly where customer_id=? and month_start=date '2026-10-01'",[sub['customer']]).fetchall()[0][0]
assert abs(Decimal(str(mrr_actual))-mrr_expected)<Decimal('0.000001')
checks={'deal':{'deal_id':deal['deal_id'],'amount_local':deal['amount'],'currency':deal['currency'],'close_date':deal['closed_at'][:10],'rate':str(fx(deal['currency'],deal['closed_at'][:10])),'raw_expected_usd':str(expected),'mart_usd':str(actual)},'order':{'order_id':order['order_id'],'gross_cents':order['gross_cents'],'fee_cents':order['platform_fee_cents'],'rate':str(fx(order['currency'],order_day.date().isoformat())),'raw_expected_usd':str(order_expected),'mart_usd':str(order_actual)},'mrr':{'customer_id':sub['customer'],'annual_amount_cents':sub['plan_amount'],'quantity':sub['quantity'],'raw_expected_usd':str(mrr_expected),'mart_usd':str(mrr_actual)}}
queries={
'identity':"select match_method,count(*) as customers from intermediate.int_billing_customer_to_account group by 1 order by 1",
'accounts':"select count(*) as canonical_accounts from marts.dim_accounts",
'deals':"select count(*) as non_deleted_deals,count(*) filter(where ever_went_backwards) as backward_deals,count(*) filter(where is_amount_missing) as missing_amounts from marts.fct_deals",
'pipeline_march':"select stage,count(*) as deals,round(sum(amount_usd),2) as usd from marts.fct_pipeline_daily where pipeline_date=date '2026-03-01' group by stage order by stage",
'pipeline_rows':"select count(*) as rows from marts.fct_pipeline_daily",
'reconciliation':"select count(*) as won_deals,count(*) filter(where matched_customers>0) as with_account_billing_link,count(*) filter(where attributed_invoice_count>0) as with_post_close_invoices,count(*) filter(where has_complete_year) as with_complete_year,round(sum(crm_amount_usd) filter(where has_complete_year and attributed_invoice_count>0 and crm_amount_usd is not null),2) as mature_matched_crm_usd,round(sum(first_year_billed_usd) filter(where has_complete_year and attributed_invoice_count>0 and crm_amount_usd is not null),2) as mature_matched_billed_usd from marts.fct_deal_revenue_reconciliation",
'mrr_latest':"select month_start,round(sum(mrr_usd),2) as mrr_usd,round(sum(previous_mrr_usd),2) as opening_mrr,round(sum(new_mrr),2) as new_mrr,round(sum(expansion_mrr),2) as expansion,round(sum(contraction_mrr),2) as contraction,round(sum(churn_mrr),2) as churn,round(sum(reactivation_mrr),2) as reactivation from marts.fct_mrr_movements where month_start=date '2026-10-01' group by month_start",
'metrics':"select sum(won_count)::double/sum(closed_count) as win_rate,avg(days_to_close) as average_sales_cycle from marts.metric_sales_outcomes",
'first_revisit':"select deal_id,stage,entered_at,exited_at from intermediate.int_deal_stage_spells where deal_id=(select min(deal_id) from marts.fct_deals where ever_went_backwards) order by entered_at"
}
report={'manual_checks':checks,'summaries':{}}
for name,sql in queries.items():
 rows=con.execute(sql).fetchall();cols=[x[0] for x in con.description]
 report['summaries'][name]={'sql':sql,'rows':[dict(zip(cols,r)) for r in rows]}
out=ROOT/'docs/validation/business_checks.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2,default=str)+'\n');print(json.dumps(report,indent=2,default=str));con.close()
