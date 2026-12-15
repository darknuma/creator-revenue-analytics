---
title: Creator revenue · Sales leadership
---

Synthetic data · Reporting through **31 October 2026** · USD · UTC day end

```sql dates
select distinct strftime(pipeline_date::date, '%Y-%m-%d') as report_date from revenue.coverage order by report_date desc
```

<Dropdown data={dates} name=report_date value=report_date title="Pipeline date" defaultValue="2026-10-31" />

```sql segments
select distinct segment from revenue.pipeline order by segment
```

<Dropdown data={segments} name=segment value=segment title="Pipeline and funnel segment" defaultValue="%">
    <DropdownOption value="%" valueLabel="All segments" />
</Dropdown>

```sql headline
select open_pipeline_usd, won_to_date_usd, remaining_target_usd, forecast_bookings_usd,
    targeted_pipeline_usd / nullif(remaining_target_usd, 0) as coverage
from revenue.coverage where pipeline_date = '${inputs.report_date.value}'::date
```

<BigValue data={headline} value=open_pipeline_usd title="Open pipeline · all segments" fmt=usd0 />
<BigValue data={headline} value=won_to_date_usd title="Quarter bookings to date" fmt=usd0 />
<BigValue data={headline} value=coverage title="Pipeline / remaining target" fmt=num2 />
<BigValue data={headline} value=forecast_bookings_usd title="Illustrative quarter forecast" fmt=usd0 />

## Where pipeline stands

```sql stage_pipeline
select stage, min(stage_rank) as stage_rank, sum(deals) as deals, sum(pipeline_usd) as pipeline_usd
from revenue.pipeline
where pipeline_date = '${inputs.report_date.value}'::date
and segment like '${inputs.segment.value}'
group by stage order by stage_rank
```

<BarChart data={stage_pipeline} x=stage y=pipeline_usd yFmt=usd0 sort=false title="Open pipeline by stage" />

Historical stages are reconstructed from events. Amounts, segment, owner and deletion state use the current export.

## Where deals progress

```sql cohorts
select distinct strftime(cohort_month::date, '%Y-%m-%d') as cohort_date from revenue.funnel order by cohort_date desc
```

<Dropdown data={cohorts} name=cohort value=cohort_date title="Creation cohort month" defaultValue="2026-03-01" />

```sql conversion
select stage || ' → ' || next_stage as transition, min(stage_rank) as stage_rank,
    sum(entered_deals) as entered_deals, sum(converted_deals) as converted_deals,
    sum(converted_deals)::double / nullif(sum(entered_deals), 0) as conversion_rate
from revenue.funnel
where cohort_month = '${inputs.cohort.value}'::date
and segment like '${inputs.segment.value}'
group by stage, next_stage order by stage_rank
```

<BarChart data={conversion} x=transition y=conversion_rate yFmt=pct1 sort=false title="Adjacent-stage conversion" />

Each deal counts once per transition. Skipped stages are not inferred. Cohorts show outcomes through the reporting cutoff, independently of the pipeline date selector; newer cohorts have less time to mature.

## Attainment against target

```sql attainment
select rep, is_active, bookings_target_usd, closed_won_usd,
    closed_won_usd / nullif(bookings_target_usd, 0) as attainment, unvalued_won_deals
from revenue.attainment
where fiscal_year = year('${inputs.report_date.value}'::date)
and fiscal_quarter = quarter('${inputs.report_date.value}'::date)
order by closed_won_usd desc
```

<DataTable data={attainment}>
    <Column id=rep title="Rep" />
    <Column id=is_active title="Active" />
    <Column id=bookings_target_usd title="Target" fmt=usd0 />
    <Column id=closed_won_usd title="Booked" fmt=usd0 />
    <Column id=attainment title="Attainment" fmt=pct1 />
    <Column id=unvalued_won_deals title="Wins missing amount" />
</DataTable>

Attainment shows the selected quarter through 31 October 2026. Departed reps stay visible. Missing targets are blank; they are not zero targets.

## Forecast assumptions

Forecast = bookings to the selected date + open pipeline × stage probability. Lead 5%, qualified 15%, demo 30%, proposal 50%, negotiation 70%. This assumes the weighted pipeline could close within the quarter; the data has no expected-close dates. These probabilities are illustrative, not a trained model. Coverage includes only reps with a target and is blank when the remaining target is zero.
