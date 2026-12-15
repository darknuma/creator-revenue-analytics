# Modelling decisions and operating contract

## Reporting boundary and time

`as_of_date` defaults to **2026-10-31**, the dataset's documented end. This is not the current date. dbt connections set UTC; naive commerce timestamps and load times are interpreted as UTC. ISO offsets are converted to the same timeline. MRR includes completed months only. Daily pipeline is measured immediately before midnight starting the next day. Run a full refresh when moving the reporting date backwards; incremental orders are append/update, not an as-of deletion mechanism.

## Grains and identity

Every staging primary key has uniqueness and non-null tests. Staging handles casting, casing, whitespace and delivery deduplication. Orders retain the greatest `_loaded_at`; equal timestamp ties use a stable normalized payload hash. The source lacks a revision number, so this tie is deterministic rather than proof of business precedence. Exact history deliveries collapse in staging. Different events at the same instant are resolved in intermediate before finding changes.

Accounts normalize case, whitespace and `www.`. The smallest source account ID becomes canonical; timestamps on duplicate synthetic records are not a reliable original-record signal. Blank domains never merge. Contacts follow the same mapping pattern using normalized email. The complete source-to-canonical mapping remains available. Domain deduplication assumes one company per non-generic domain; shared parent/subsidiary domains would require a curated exception table in production.

Billing uses a valid metadata account ID first, then a non-generic normalized email domain. Invalid metadata and metadata/domain disagreement are explicit flags. Generic domains cannot establish company identity. The result is 198 metadata links, 147 domain links and 2,609 unmatched customers. Unmatched does not mean erroneous: the generator deliberately includes self-serve customers. Tests prove uniqueness for observable won-deal billing candidates; they cannot prove the identity of unmatched generic-email customers.

## Stage history and sales

A revisit creates a separate stage spell. Consecutive repetitions of the same stage collapse. Intervals use `[entered_at, exited_at)`; open durations stop at the reporting boundary. Closed-lost is a terminal outcome, not a backwards move. Furthest stage is based on the maximum positive progress rank, preserving visits before a loss.

Pipeline uses historical stages and current account/owner/amount/deletion state. Historical amounts and assignments cannot be recovered from this export. The full history creates 258,324 deal-day rows, so a large deployment should partition dates and rebuild only intervals affected by events. Event time controls history ordering; load time controls ingestion. A late event can restate the past.

Conversion counts distinct deals that actually visited both adjacent stages in order. A skipped stage is not invented. Cohorts use deal creation month and current segment; younger cohorts have had less time to convert. Closed win rate is won divided by won plus lost. Average sales cycle covers both closed outcomes. Missing deal amounts remain NULL and are counted separately; monetary totals are sums of known amounts, not complete valuations.

Quarterly attainment retains inactive and unassigned reps, and includes bookings even when no target exists. Quarter means calendar quarter because no fiscal-calendar mapping is supplied. A missing target remains NULL. Pipeline coverage aggregates targeted reps only, floors each rep's remaining target at zero, and returns NULL when the denominator is zero. Over-attainment by one rep does not erase another rep's remaining target.

## Revenue

Orders measure creator proceeds: completed gross minus platform fees. Refunded and disputed orders conservatively contribute a loss equal to the fee, assuming the platform keeps its fee and disputed proceeds are reserved. There are no partial-refund or dispute-resolution fields. This is a documented scenario, not a universal payment-provider rule; it is not platform fee revenue. Unsupported future statuses must be added deliberately.

Subscription MRR is recurring contract value immediately before completed month-end, regardless of the row's eventual status. Annual price / 12, cents / 100, and quantity are all included. Customers remain on the calendar after churn, making their zero balance observable. MRR is not invoice collections or recognized revenue. NRR retains only the opening positive-MRR cohort and excludes both new customers and reactivation.

Reported USD movements include currency effects in expansion/contraction. A separate constant-currency metric would be needed to isolate commercial expansion. All calculations retain precision until display; reconciliations allow a 0.000001 tolerance. FX fills forward only; USD is one; absence of an initial rate is a hard test failure, not a future-rate backfill.

## CRM-to-billing comparison

Of 441 non-deleted won deals, 365 have an account-level billing link and 238 have invoices in the assigned post-close window. There are 285 deals with a full observed year after close. For the subset with a complete year, attributed invoices and a known CRM amount, CRM totals $3,435,807.63 against $125,947.83 billed. The difference is $3,309,859.80. This is not evidence of real leakage: the dataset is synthetic and CRM deal sizes and billing plans are generated independently, billing may predate the sale, and account matching does not establish a contractual deal-to-invoice relationship.

The attribution proxy takes invoices from close through one year, ending earlier at the next win for the account. This prevents the same invoice being counted against multiple wins. Paid and uncollectible amounts contribute to billed revenue; only paid amounts contribute to collected revenue; void/refunded invoices are excluded. `matched_customers`, `attributed_invoice_count`, `account_first_invoice_at` and `has_complete_year` make missing attribution and right-censoring visible. Zero attributed billing is not proof the customer paid nothing. A production model needs a contract/order key connecting the systems.

## Incremental updates and snapshots

`fct_orders` compares each source winner against the stored order's load time and payload hash. This catches updates and new keys older than a global watermark, including equal-time payload changes, without rewriting unchanged rows. The cost is scanning the source/current-key index; CSV is a demo ingestion layer, not a scalable CDC feed. Production should supply immutable batches with monotonic ingestion offsets and merge changed keys. A full refresh is required after FX/product corrections, removal of source rows, or changing calculation policy. `_loaded_at` is the only available version-order signal; the model cannot infer an older-delivered row's true upstream revision.

A check-strategy deal snapshot tracks business fields and invalidates hard deletions. Its validity time is observation time, not historical source event time. The isolated seed-7/scale-0.2 experiment changed the dataset from 2,600 deals to 520: all 2,600 old versions expired and 520 new versions appeared. A replay did not create more versions. That is evidence the snapshot captures replacement exports; it is not a simulated business history of the same 520 companies.

## CI and dependencies

PR CI builds the actual base SHA in a separate checkout into a shared temporary warehouse. The changed branch then uses `state:modified+ --defer` against the base manifest; deferred relations actually exist. Main builds run fully. SQLFluff enforces casing, spacing, aliases, explicit join types, unused CTEs, line length and final newlines. DuckDB-compatible `USING` and wildcard passthroughs are allowed intentionally. dbt tests, rather than autofix output, establish SQL correctness.

The semantic YAML follows dbt 1.12. `scripts/validate_metrics.py` asks MetricFlow to compile each requested metric, executes that SQL in DuckDB, and checks an independent aggregate. Evidence uses pinned npm packages and a lockfile. Its CSV inputs are aggregate exports without customer or buyer emails; exports and build output are regenerated. Strict source/build commands turn query failures into failing checks.

## AI skills

No additional AI skill is required to make this pipeline work. Deterministic SQL, explicit contracts and reproducible tests are the core. A reusable dbt modelling/review skill could encode these conventions, and a semantic-layer skill is useful when evolving metrics. The official [dbt semantic-layer skill](https://github.com/dbt-labs/dbt-agent-skills/blob/main/skills/dbt/skills/building-dbt-semantic-layer/SKILL.md) is an optional candidate, not a dependency installed by this work. AI-assisted code and prose still need the same source reconciliation and review.

References checked for dependencies and semantic syntax: [maintained dbt-expectations package](https://hub.getdbt.com/metaplane/dbt_expectations/latest/), [dbt semantic models](https://docs.getdbt.com/docs/build/semantic-models), and [Evidence](https://docs.evidence.dev/). Local installed package APIs were used to validate the pinned versions.
