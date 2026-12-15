# Build log

These are first-person project notes from an AI-assisted implementation on **14 December 2026**. They record observable problems, decisions and validation, not a fabricated history of time spent stuck. The existing notebook and dependency additions were preserved. The data cutoff is 31 October 2026; it is separate from the session date.

## 2026-12-14 · Level 0 · Establish the raw contract

**What I set out to do:** Work out the grain, keys, quality problems and billing links before reading the generator.

**What actually happened:** I profiled all 12 CSV tables and saved the SQL and counts in `data_profile.md`. I found duplicate domains and contact emails, missing acquisition sources, missing owners and amounts, formatted numeric strings, soft deletes, inactive reps, mixed stage casing, duplicate events, order redeliveries, timestamp variants, missing FX dates and invoice collection differences.

**Where I got stuck:** The installed DuckDB 2.0 relation API no longer supports `relation.fetchone()`. Mixing an incompletely consumed cursor result with another query also raised a resource-in-use exception.

**What I tried / fixed:** I switched the profiling script to `execute(...).fetchall()` and consumed each result before reusing the connection. That made profiling repeatable rather than tied to a notebook's execution state.

**A number I checked:** 40,406 order deliveries contain 40,000 distinct order IDs. Billing metadata is present for 198 / 2,954 customers (6.70%); every customer has an email domain, but only a small subset can safely match CRM.

**Generator audit:** The initial profile found the major planted problem families but only detected 40 redundant account records with lowercase/trim. Opening the generator revealed the additional `www.` normalization, which brings the collapse to 60. I also had not separately measured late history loads, and had grouped the two ISO offset variants together. Those gaps are recorded in `generator_audit.md`; they are not retrospectively claimed as discoveries made before inspection.

**Sales-leader explanation:** A populated email address does not mean billing can be attributed to a company. Generic domains and self-serve users remain unmatched.

## 2026-12-14 · Levels 1–2 · Normalize sources and preserve history

**What I set out to do:** Build all staging models and the five intermediate models with explicit grains.

**What I decided:** Staging owns source types and delivery cleanup. Entity identity and temporal intervals belong in intermediate models. Smallest normalized-domain account ID becomes canonical; every original ID remains in a mapping. Valid billing metadata takes precedence over domain. A revisit becomes another spell; repeating the same state consecutively does not.

**What failed:** A first package download could not resolve dbt Hub in the restricted shell. The approved dependency-download path installed the maintained dbt-expectations package and its dependencies.

**What fixed it:** UTC session settings normalize naive and offset timestamps consistently. Same-instant history ties are resolved before the previous-state window. FX uses a full calendar and forward-fill, with no future-rate backfill.

**A number I checked:** The canonical account table contains 1,400 companies from 1,460 account records. Billing resolves to 198 metadata links plus 147 domain links; 2,609 customers remain unmatched. Nine missing deal amounts stay NULL.

**Validation:** Unique/non-null staging keys; non-overlapping spells; candidate won-deal billing mappings; generic-domain exclusion; complete FX calendar and non-null rates.

## 2026-12-14 · Level 3 · Make sales questions explicit

**What I set out to do:** Write `sales_questions.md` before implementing the marts, then build pipeline, funnel and attainment from stated definitions.

**What I decided:** End-of-day pipeline is a daily stock. Stage-to-stage conversion uses actual distinct deal visits, not event counts or inferred skipped stages. Targets use calendar quarters; departed and unassigned reps remain visible. Missing targets stay NULL.

**What needed qualification:** Historical stages are available, but amounts, ownership, segment and deletions are only current state. I labelled pipeline as restated rather than claiming a historical attribute snapshot.

**A number I checked independently:** Raw `deal_00013` has EUR 11,696.73 and a 1 March 2024 FX rate of 1.07608. Multiplication gives USD 12,586.6172184, matching the mart. Pipeline contains 334 open deals on 1 March 2026 and 258,324 rows across the full history. Of 2,546 non-deleted deals, 92 went backwards.

**Sales-leader explanation:** More stage entries do not mean more opportunities. A deal can return to proposal, and counting both visits as separate opportunities exaggerates the funnel.

**Post:** `writing/01_deals_dont_move_in_straight_lines.md`.

## 2026-12-14 · Level 4 · Reconcile revenue balances

**What I set out to do:** Model net order proceeds, monthly contract MRR, movements, and CRM/billing differences.

**Where I got stuck:** DuckDB rejected the first MRR query because `GROUP BY ALL` combined an aggregate alias with an ungrouped FX column. A first unit fixture used different expected columns on different rows, causing its values to align with the first row's column list.

**What fixed it:** Explicit MRR grouping and a consistent expected-row schema. The fixture now covers every movement, including reactivation, which the generated October data does not exercise. Another fixture checks annual quantity and contracts changing exactly at midnight.

**What I decided:** Keep zero customer-months after churn; annual plans divide by twelve and multiply quantity. MRR uses contract periods, not cash collection. FX movements remain in reported-USD expansion/contraction. Refund/dispute order proceeds conservatively retain the fee as a loss; that assumption is explicit.

**Numbers checked independently:** `ord_0000003`: `(900 − 62) / 100 × 1.11295 = $9.326521`. Customer `cus_000113`: 59,000 annual cents × five units / 100 / 12, then month-end FX, gives $299.830625. Both match their marts. October closing MRR is $169,005.99, from an opening $166,424.84; unrounded movement components reconcile.

**Sales-to-revenue finding:** Mature matched deals with known CRM values total $3,435,807.63, versus $125,947.83 attributed billed revenue. The synthetic generator chooses CRM sizes and billing plans independently. Account links and invoice windows do not prove contractual attribution; I documented that limitation and prevented invoice double counting across successive wins.

**Post:** `writing/02_making_mrr_waterfall_add_up.md`.

## 2026-12-14 · Level 5 · Prove replay behavior and metrics

**What I set out to do:** Test snapshots and incremental updates in disposable project copies, build actual MetricFlow definitions, and make CI use a real base state.

**What I decided:** Orders compare per-key load time plus normalized payload hash. A global maximum load time would miss old-dated new keys and delayed corrections. Unchanged rows are skipped. FX/product corrections or removed input rows require a full refresh.

**Experiments:** I appended five deliveries: three old-order corrections, one old-dated new key, and an equal-time payload tie. The updates landed, replay was idempotent, and comparison with a full refresh found zero differing rows. A separate seed-7/scale-0.2 export turned 2,600 current snapshot rows into 3,120 historical versions: 2,600 expired, 520 active, with no duplicate active IDs. Repeating the snapshot added no versions. Original inputs were not overwritten.

**Semantic validation:** MetricFlow compiled and executed all four requested metrics. Independent SQL agreed: win rate 20.6074766%, average closed sales cycle 25.5185748 days, latest pipeline coverage 5.3870381, and latest NRR 96.1745281%. Stock measures select the latest date instead of adding balances across time.

**CI experiment:** An isolated baseline warehouse and manifest were built. A change to `fct_orders` selected that model and five dependent tests under `state:modified+ --defer`; the unchanged sales model was excluded. All six selected nodes passed. Hosted GitHub Actions execution still requires the branch to be pushed.

**Lint issue:** Broad SQLFluff autofix removed column aliases on a `VALUES` table, which dbt caught. I restored the aliases and configured a focused rule set compatible with DuckDB. Lint output is not treated as evidence of semantic correctness.

## 2026-12-14 · Level 6 · Make the results inspectable

**What I set out to do:** Build one Evidence page, generate dbt documentation and lineage, and turn the build findings into two publishable drafts.

**What failed:** Evidence's dependency resolution selected an incompatible TypeScript peer. I pinned its required 5.4.2 version and committed the npm lockfile. The initial source build could not install the DuckDB WASM parquet extension under the restricted shell, yet the default command returned success. I enabled strict sources and the correct `build:strict` command, then reran with dependency access. Strict mode now fails on query errors.

**Presentation:** The dashboard has date and segment controls, pipeline by stage, cohort conversion, quarterly attainment and an assumption-based forecast. Its CSV interface contains aggregate results, not customer/buyer emails. Historical limitations, reporting dates and forecast probabilities are visible beside the numbers.

**Publication status:** Two completed drafts are in `docs/writing/`. The user requested publication to their blog and will supply the destination. Publication is pending that URL/platform and access; no post has been sent or claimed published.

**Evidence:** Reproducible outputs live in `docs/validation/`; decisions and run instructions are in `docs/decisions.md` and the README. The notebook was not modified.

## 2026-12-15 · Handoff status

The final warehouse build passed 98 data tests and three unit fixtures, covering 32 models and two snapshots. SQLFluff and independent MetricFlow checks passed. Owner SCD2 and a mid-quarter team-transfer fixture were added. Static portability results are documented without claiming cloud execution.

The dashboard's browser run still showed loading states. I changed date dropdown inputs to explicit ISO date strings; the subsequent strict Evidence build passed. Final browser verification could not run because automatic approval review hit a usage limit. This was a review-service failure, not a safety rejection. The dashboard checkbox remains open. No successful final browser result is claimed.

Pre-commit is installed and dbt-checkpoint hooks are configured, but the hooks have not been executed. Blog publication awaits the user's URL/platform. Hosted CI awaits pushing the branch; an actual cloud migration awaits a target and credentials.
