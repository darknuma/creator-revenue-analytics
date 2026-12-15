# Deals don’t move in straight lines

*Draft for review. This project uses synthetic data, not a real company’s sales results.*

A sales leader asks a reasonable question: how long are deals spending in proposal? They want to know whether the team needs better proposals, faster approvals, or help getting the right people into the room. Before answering, I need to decide what “spending time in proposal” actually means.

In this project, a deal can enter proposal, return to demo, and enter proposal again. If I group the history by deal and stage, then subtract the first entry from the last exit, I count the intervening demo work as proposal time. The SQL runs. The explanation is wrong.

I started by checking the source before opening the data generator. The history export contained 9,518 rows, including 152 repeated event IDs. Stage names also arrived with inconsistent casing. Those problems need cleaning, but neither explains away the backward movement. After normalization, the data still contains real returns to earlier stages.

The distinction matters. A delivery duplicate represents the same event received again. A revisit represents a new event in the life of the deal. Removing both with the same deduplication rule would erase useful business information.

## One deal made the decision concrete

`deal_00017` entered demo, progressed to proposal, went back to demo, and then returned to proposal. Here is the relevant part of its history, shown in UTC:

| Visit | Stage | Entered | Next transition |
|---|---|---|---|
| First demo | demo | 30 September 2026, 14:55 | 15 October, 21:55 |
| First proposal | proposal | 15 October, 21:55 | 20 October, 15:55 |
| Second demo | demo | 20 October, 15:55 | 22 October, 15:55 |
| Second proposal | proposal | 22 October, 15:55 | Still open at cutoff |

The two proposal visits answer different questions. The first tells me how long the deal spent there before returning to demo. The second tells me how long it has been waiting since coming back. Combining them would hide the return and mislabel two days of demo work.

I therefore made a stage visit the grain of the intermediate model: one row per deal per distinct visit. A return creates another row. Consecutive events repeating the same stage do not create another visit, because there was no actual stage change. Events at the same timestamp need a deterministic winner before calculating the previous stage.

The core operation is small:

```sql
select
    history_id as stage_spell_id,
    deal_id,
    stage,
    changed_at as entered_at,
    lead(changed_at) over (
        partition by deal_id
        order by changed_at, history_id
    ) as exited_at
from stage_changes;
```

This is the shape of the calculation; the full model also handles normalization, repeated states, stage ranks and the reporting cutoff. I use intervals where entry is included and exit is excluded. That gives a transition one owner at any instant and prevents two stages from claiming the same slice of time.

An open visit has no known exit. Its duration is measured through the reporting cutoff, not through whatever date the query happens to run. For this dataset, that cutoff is 31 October 2026. This keeps the result reproducible and avoids presenting future time as observed sales activity.

## The same decision changes pipeline reporting

Once I have visits, I can ask which stage owned a deal immediately before the end of a selected UTC day. That becomes the daily pipeline fact: one open deal per day. On 1 March 2026, the model reports 334 open deals across the five open stages.

That number comes from 96 leads, 61 qualified deals, 82 in demo, 52 in proposal and 43 in negotiation. These are deal counts at one point in time. Adding those counts over a month would count the same opportunity repeatedly, so daily pipeline is a stock measure rather than a monthly flow.

Across the full reporting period, the pipeline table contains 258,324 rows. That is manageable in DuckDB, but it also makes the scaling cost visible. The row count depends on how long deals remain open, not just how many deals arrive. In a larger warehouse, I would partition by reporting date and rebuild affected dates when late history arrives.

There is another limitation I need to state clearly: the export has historical stage events, but only current deal amounts, ownership, segmentation and deletion flags. I can reconstruct historical stage membership. I cannot honestly claim to reconstruct every attribute as it was known on that day. The dashboard labels those fields as restated from the current export.

## How I checked it

I added a singular test that looks for overlapping visits within a deal. Another test checks that each daily pipeline row was actually open at that day’s end. Primary-key tests prevent duplicate deal-day rows, and the stage-duration check rejects negative durations. These checks protect different assumptions; a unique key alone cannot prove the time logic is right.

I also inspected the actual transitions for `deal_00017`, rather than relying only on an aggregate passing. Across the 2,546 non-deleted deals, 92 had moved backwards at least once. That result makes the revisit rule material to this dataset, not just an edge case in the documentation.

At a real company, I would agree with sales operations on reopened opportunities, simultaneous events, and whether a new sales cycle should get a new deal ID. I would also ask for source change history on amounts and ownership before promising historically accurate rep reporting.

The useful engineering decision here is preserving the event that explains the business behavior. Once a return to demo survives the model, sales can investigate it. If I flatten it away, no dashboard can recover the story later.

Repository: [creator-revenue-analytics](https://github.com/darknuma/creator-revenue-analytics). Local model: [int_deal_stage_spells.sql](../../models/intermediate/int_deal_stage_spells.sql). Validation: [business checks](../validation/business_checks.json). Replace the model link with the committed permalink before external publication; this draft has not been published.
