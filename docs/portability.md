# Cloud portability exercise

The DuckDB solution is complete locally. An actual BigQuery or Snowflake swap is pending a target project/account and credentials; no cloud execution has been performed. This is an explicit remaining stretch item, not a claim that changing an adapter makes the project portable.

I ran `scripts/check_portability.py` against the compiled SQL for the 32 project models. Static SQLGlot translation succeeded for 31 models targeting BigQuery and all 32 targeting Snowflake. The BigQuery translation rejects the implicit `NULLS LAST` in the historical `MAX` window used by MRR movements. This is a parser/translation finding, not evidence the other translated queries execute correctly. The exact results are in `validation/portability_checks.json`.

| DuckDB construct | Required cloud change |
|---|---|
| `read_csv(..., all_varchar=true)` source locations | Load raw CSVs into cloud staging tables with an ingestion contract; replace external locations with database/schema identifiers. |
| `generate_series` and interval arithmetic | Dispatch a date-spine macro or use a calendar table. BigQuery typically uses date arrays; Snowflake can use a generated row set. |
| `::timestamptz`, `to_timestamp(epoch)` | Use adapter-specific UTC conversion. BigQuery timestamp seconds and Snowflake timestamp variants have different semantics. |
| `epoch(exited_at - entered_at)` | Dispatch an elapsed-seconds expression; confirm precision rather than truncating to whole days. |
| `GROUP BY ALL`, `QUALIFY`, aggregate aliases | Confirm engine/version support, or use explicit groups and an outer select. |
| `to_json(row)` payload hash | Use a fixed ordered column list and canonical serialization so the tie-break hash is stable across engines. |
| `last_value(... ignore nulls)` and window defaults | Specify frames and verify null ordering; do not assume a translator preserves all window semantics. |
| `'infinity'::timestamptz` | Replace with a supported upper-bound date or explicit open-interval logic. |
| Incremental delete+insert | Select a supported merge strategy; retain per-key revision handling and compare with a full refresh. |
| Local database names in compiled SQL | Recompile using the cloud profile and source definitions; do not execute the DuckDB-qualified output as-is. |

A cloud acceptance run should reload the same immutable input batch, run the complete dbt suite, compare the raw business checks, verify timestamp boundary fixtures, and execute all four MetricFlow metrics. Only after that would I mark the adapter swap complete. Costs and credentials are outside the local exercise.

The owner SCD2 stretch is implemented separately: `owners_snapshot`, `dim_owner_history`, and `fct_deal_owner_team`. A fixture moves rep 101 from SMB to enterprise exactly on 15 February 2026 and verifies both sides of the half-open boundary. Actual history starts when snapshots are observed; earlier team assignments remain unknown.

The pre-commit stretch has a pinned dbt-checkpoint configuration. It does not install a Git hook or change the Git index automatically.
