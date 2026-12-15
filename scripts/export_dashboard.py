"""Export aggregate, non-PII dashboard inputs from the tested warehouse."""
from pathlib import Path
import os
import duckdb
ROOT=Path(__file__).resolve().parents[1]
con=duckdb.connect(os.environ.get('DBT_DATABASE_PATH',str(ROOT/'creator_revenue.duckdb')),read_only=True)
queries={
'pipeline':'''select pipeline_date, segment, stage, stage_rank, count(*) as deals, sum(amount_usd) as pipeline_usd,
    sum(amount_usd * forecast_probability) as weighted_pipeline_usd
    from marts.fct_pipeline_daily group by all''',
'funnel':'''select cohort_month, segment, stage, next_stage, stage_rank, entered_deals, converted_deals from marts.fct_funnel_conversion''',
'attainment':'''select a.fiscal_year, a.fiscal_quarter, coalesce(o.first_name || ' ' || o.last_name, 'Unassigned') as rep,
    coalesce(o.is_active,false) as is_active, a.bookings_target_usd, a.closed_won_usd, a.won_deals, a.unvalued_won_deals
    from marts.fct_rep_attainment a left join marts.dim_owners o using(owner_id)''',
'coverage':'''select pipeline_date, sum(open_pipeline_usd) as open_pipeline_usd, sum(targeted_pipeline_usd) as targeted_pipeline_usd,
    sum(weighted_pipeline_usd) as weighted_pipeline_usd, sum(won_to_date_usd) as won_to_date_usd,
    sum(remaining_target_usd) as remaining_target_usd, sum(forecast_bookings_usd) as forecast_bookings_usd
    from marts.fct_pipeline_coverage_daily group by all'''
}
for name,sql in queries.items():
    out=ROOT/'dashboard/sources/revenue'/f'{name}.csv'
    con.execute(f"copy ({sql}) to '{out}' (header, delimiter ',')")
    print(name,con.execute(f'select count(*) from ({sql})').fetchall()[0][0])
con.close()
