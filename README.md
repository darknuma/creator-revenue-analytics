# Creator Platform Revenue Analytics

A complete local dbt + DuckDB analytics project for a fictional creator platform, with an Evidence sales dashboard. All source data is synthetic. Reporting runs through **31 October 2026**; the date is an explicit variable, not today's date.

The project answers:

- How much open pipeline existed at the end of a chosen day, by stage and segment?
- Where do deals stall or move backwards, and which cohorts progress?
- How are active, departed and unassigned reps tracking against quarterly targets?
- How do annual plans, quantity, churn and reactivation affect MRR and NRR?
- How far do CRM bookings differ from billing, under an explicit attribution rule?

## Run the warehouse

Python 3.12+ is recommended. The existing environment was verified with Python 3.14, dbt Core 1.12.7 and DuckDB 2.0.1.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Generate only on a fresh checkout; this replaces data/raw/.
python scripts/generate_data.py --seed 42
export DBT_PROFILES_DIR=.
dbt deps
dbt build
```

If raw CSVs already exist, skip generation. The warehouse is `creator_revenue.duckdb`; schemas are `staging`, `intermediate`, `marts` and `snapshots`. Override the warehouse path with `DBT_DATABASE_PATH`. Override the reporting cutoff with `dbt build --vars '{as_of_date: "2026-10-31"}'`. Use a full refresh after moving the cutoff backwards or changing reference data/calculation policy. Raw exports and generated artifacts are ignored by Git.

## Open the dashboard

Node 22 is the CI target. First export the warehouse aggregates, then build Evidence:

```bash
python scripts/export_dashboard.py
cd dashboard
npm ci
npm run sources
npm run build
npm run preview
```

Open **http://127.0.0.1:3001**. The page includes date/segment filters, pipeline by stage, cohort conversion, rep attainment and an illustrative forecast. `npm run dev` starts the editing server. Source and production build commands use strict mode. The dashboard packages are pinned to the tested npm Evidence release; source loading may download DuckDB's WASM parquet extension on first use.

**Dashboard validation status:** the latest date-filter fix passes the strict production build. The previous browser run remained on loading states; final browser verification was blocked by the approval-review service usage limit. Do not treat the dashboard as fully verified yet.

## Validate the work

```bash
dbt build
sqlfluff lint models macros snapshots tests --disable-progress-bar
python scripts/check_business_numbers.py
python scripts/validate_metrics.py
python scripts/validate_production.py
python scripts/validate_slim_ci.py
dbt docs generate
```

The production and Slim CI scripts use temporary copies; they do not overwrite the working raw data. Stored evidence is in [docs/validation](docs/validation/): independent raw calculations, compiled MetricFlow queries, late-delivery/full-refresh comparison, snapshot replay and deferred state-selection checks. dbt includes key, relationship, date-coverage, temporal-overlap, waterfall and source-reconciliation tests, plus focused fixtures for MRR movements and an owner changing teams mid-quarter.

GitHub Actions builds the PR's actual base SHA into a temporary warehouse, then runs `state:modified+ --defer` using that base manifest. Main runs a full build. A second job builds the dashboard. The workflow is implemented and locally exercised; a hosted run awaits pushing the branch.

Optional pre-commit hooks are in [.pre-commit-config.yaml](.pre-commit-config.yaml). Install `pre-commit` and run `pre-commit install` when ready to enable them for your checkout.

## Key decisions

| Problem | Decision and consequence |
|---|---|
| Duplicate deliveries | Latest load per order; stable payload hash breaks equal-time ties. Per-key incremental comparisons catch arrivals behind a global watermark. |
| Duplicate companies/people | Normalized domain/email mappings preserve every original ID. Generic billing domains do not create matches. |
| Backwards deals | Every distinct stage visit has its own half-open interval; terminal losses are not backwards progression. |
| Historical pipeline | Stage history is reconstructed; amount, owner, segment and deletion state are restated from the current export. |
| Missing amounts and targets | Keep NULL and expose completeness counts. Monetary totals contain known amounts only. |
| FX | Last known rate on/before each calendar date; no future-rate fill; USD = 1. |
| MRR | Completed month-end contract value; annual / 12 × quantity; zero months remain after churn. |
| Retention | Opening customer cohort only; new and reactivation are excluded. Reported-USD changes include FX effects. |
| Orders | Creator proceeds after fees; refunds/disputes conservatively retain fees as losses. No partial-refund data exists. |
| Sales versus billing | Post-close account invoice window capped at one year and the next win; attribution and incomplete-year flags remain visible. |
| Owner SCD2 | Snapshot observation time is honest: no historical team is fabricated before collection began. A fixture verifies a mid-quarter transfer. |

Full rationale, formulas and limitations: [decisions](docs/decisions.md). Actual problems, fixes and numbers: [build log](docs/BUILD_LOG.md). Raw evidence: [data profile](docs/data_profile.md) and [generator audit](docs/generator_audit.md).

The independently checked examples include a EUR deal worth $12,586.6172184, a GBP order yielding $9.326521 after fees, and an annual five-unit subscription worth $299.830625 MRR. Of 441 non-deleted won deals, 238 have invoices in the chosen post-close attribution window. See the decision log before interpreting CRM/billing differences as leakage.

## Lineage

```mermaid
flowchart LR
  CRM[CRM CSVs] --> STG[Typed staging models]
  BILL[Billing CSVs] --> STG
  SHOP[Commerce CSVs] --> STG
  REF[FX and targets] --> STG
  STG --> INT[Identity mappings, stage visits, daily FX]
  STG --> SNAP[Deal and owner snapshots]
  INT --> SALES[Deals, pipeline, funnel, attainment]
  INT --> REV[Orders, monthly MRR, movements]
  SALES --> MATCH[Deal / billing reconciliation]
  STG --> MATCH
  SALES --> METRICS[MetricFlow definitions]
  REV --> METRICS
  SALES --> DASH[Evidence sales dashboard]
  SNAP --> OWNER[Observed owner-team history]
```

Actual generated dbt lineage:

![dbt lineage](docs/images/lineage.png)

Regenerate with `dbt docs generate --profiles-dir .`, then `dbt docs serve --profiles-dir .`. The screenshot captures the dbt graph; the Mermaid diagram is a readable overview.

## Writing and remaining external steps

Two roughly 1,000-word drafts use measured examples and one focused modelling problem each:

- [Deals don’t move in straight lines](docs/writing/01_deals_dont_move_in_straight_lines.md)
- [Making the MRR waterfall add up](docs/writing/02_making_mrr_waterfall_add_up.md)

The user requested blog publication; the destination/platform is pending. These are drafts, not published posts. Commit permalinks should be attached when the code is committed. The optional cloud-warehouse exercise requires a BigQuery or Snowflake target and credentials; see [portability notes](docs/portability.md). No cloud deployment has been claimed.

No additional AI skill is necessary to run or maintain this solution. A dbt modelling/review skill and a semantic-layer skill could make future changes more consistent; SQL contracts and validation remain the source of confidence.
