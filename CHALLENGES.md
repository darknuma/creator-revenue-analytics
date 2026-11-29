# Challenges

There are no solutions here, on purpose. Each level lists what to build and how you'll know it's
done. Do them in order. Spend at least 30 minutes stuck before you look anything up, and log
what you tried in `docs/BUILD_LOG.md`. The stuck moments make the best writing.

**Rule:** don't open `scripts/generate_data.py` until you finish Level 0. The generator plants
problems in the data on purpose, and finding them yourself is part of the exercise.

---

## Level 0: Profile the raw data (no dbt yet)

Open the raw CSVs in DuckDB (`duckdb` CLI or Python) and act like the new hire who was given
the data with no documentation.

- [ ] For every source table, write down the grain (what one row means) and the candidate primary key.
- [ ] Find **at least 8 data quality problems** across CRM, billing and commerce.
- [ ] Find the two ways a billing customer *might* link to a CRM account, and work out how often each one is available.

**Done when:** `docs/data_profile.md` has the grain, primary key and problems for each table, with the SQL
that proved each problem. Then open the generator and score yourself on how many you found.

---

## Level 1: Staging

Study `stg_crm__deals.sql`, which is the worked example. Then write the rest.

- [ ] One `stg_` model for each of the 11 remaining source tables
- [ ] All Stripe epoch timestamps converted to `timestamptz`; all cents kept in columns named `*_cents`
- [ ] `stg_commerce__orders`: handle the 3 timestamp formats and the duplicate deliveries.
      Decide which copy of a duplicate wins, and write down why.
- [ ] `stg_crm__deal_stage_history`: normalise stage casing and remove exact duplicates
- [ ] Every staging model has `unique` + `not_null` on its primary key, documented in a `_<source>__models.yml`

**Done when:** `dbt build --select staging` passes, and you can explain why some cleanup belongs
in staging and some doesn't.

---

## Level 2: Intermediate (the hard part)

- [ ] `int_deal_stage_spells`: one row per deal per stage visit, with `entered_at`, `exited_at` and
      `days_in_stage`. Deals that go *backwards* a stage must be handled. Decide whether a second
      visit to `proposal` counts as a separate visit or extends the first one. There is no single
      right answer, but you need to defend yours.
- [ ] `int_accounts_deduped`: collapse duplicate accounts (look at the domains). Output an
      `account_id → canonical_account_id` mapping.
- [ ] `int_contacts_deduped`: the same for contacts, matched on a normalised email.
- [ ] `int_billing_customer_to_account`: link Stripe customers to CRM accounts. Use the metadata ID
      when it's present and fall back to the email domain when it isn't. Add a `match_method` column, and
      keep generic domains like gmail.com from creating false matches.
- [ ] `int_fx_rates_daily`: fill in weekend and holiday gaps so that every date has a rate.

**Done when:** you have custom singular tests in `tests/` that prove: (a) no deal's stage
visits overlap, (b) every won deal with billing activity maps to exactly one account, (c) the FX table
has no gaps.

---

## Level 3: Sales marts (what the job is about)

Write the questions for a sales leader before you write any SQL. Then build:

- [ ] `dim_accounts`, `dim_owners` (reps who have left still need to appear)
- [ ] `fct_deals`: one row per non-deleted deal, with amount in USD at the close date's FX rate,
      days to close, the furthest stage reached, and whether the deal ever went backwards
- [ ] `fct_pipeline_daily`: one row per open deal per day, which lets you answer "how much pipeline did we
      have on 1 March 2026, by stage?" You'll need a date spine. Think about the row count.
- [ ] `fct_funnel_conversion`: stage-to-stage conversion rates by cohort month and segment
- [ ] `fct_rep_attainment`: closed-won USD against `sales_targets` by rep and quarter

Add dbt-expectations to `packages.yml` and use at least 3 of its tests where they say
something real (for example, amounts within a plausible range, or row counts that move together).

**Done when:** each mart has a documented grain in its YAML, and you've checked one number by
hand against the raw data.

---

## Level 4: Commerce and revenue marts

- [ ] `fct_orders`: net revenue after refunds and platform fees, in USD
- [ ] `fct_mrr_monthly`: MRR per customer per month, with annual plans spread over 12 months and quantity included
- [ ] `fct_mrr_movements`: classify each customer-month as new, expansion, contraction, churn or reactivation.
      The parts of the MRR waterfall must add up to the change in MRR. Write a test that proves it.
- [ ] Connect sales to revenue: for won deals, compare CRM `amount` against first-year billed revenue.
      How far apart are they? Write a paragraph about it, because interviewers like this kind of finding.

---

## Level 5: Production habits

- [ ] **Snapshot:** add a `snapshots/deals_snapshot.sql` (check strategy). Regenerate the data with a
      different `--seed`, then run `dbt snapshot` again and look at what happened. Explain what you saw.
- [ ] **Incremental:** make `fct_orders` incremental using `_loaded_at`. Handle late-arriving
      re-deliveries correctly. Prove it: run, append late rows, run again, compare with a full refresh.
- [ ] **Semantic layer:** define a semantic model and metrics in MetricFlow for win rate, average
      sales cycle, pipeline coverage (open pipeline ÷ remaining target) and net revenue retention (NRR).
- [ ] **CI:** turn on SQLFluff and change the workflow to Slim CI (`state:modified+`, `--defer`).
- [ ] **Exposures:** declare the dashboard as an exposure.
- [ ] `generate_schema_name` macro so that the schemas are named `staging` / `marts`, not `main_staging`.

---

## Level 6: Dashboard and write-up

- [ ] One dashboard page for a sales leader: pipeline by stage, conversion funnel, attainment against target, and a forecast.
      Use Evidence.dev or Lightdash, or Omni if you get a trial.
- [ ] README: business questions, lineage diagram (`dbt docs generate`, then take a screenshot), key decisions.
- [ ] Publish 2–3 posts from your build log (see `docs/writing/`).

---

### Stretch goals

- Swap DuckDB for BigQuery or Snowflake and note what SQL broke
- Add a `dbt-osmosis` or `dbt-checkpoint` pre-commit hook
- Model a sales rep changing teams in the middle of a quarter (SCD2 on owners)
