"""Compile the actual MetricFlow definitions and execute their SQL against DuckDB."""
from pathlib import Path
import json
import duckdb
from metricflow.engine.metricflow_engine import MetricFlowEngine, MetricFlowQueryRequest
from metricflow.protocols.sql_client import SqlEngine
from metricflow.sql.render.duckdb_renderer import DuckDbSqlPlanRenderer
from metricflow_semantics.model.semantic_manifest_lookup import SemanticManifestLookup
from metricflow_semantic_interfaces.implementations.semantic_manifest import PydanticSemanticManifest

ROOT=Path(__file__).resolve().parents[1]
class CompileClient:
    sql_engine_type=SqlEngine.DUCKDB
    sql_plan_renderer=DuckDbSqlPlanRenderer()
    def render_bind_parameter_key(self,key):return '$'+key
manifest=PydanticSemanticManifest.parse_raw((ROOT/'target/semantic_manifest.json').read_text())
engine=MetricFlowEngine(SemanticManifestLookup(manifest),CompileClient())
con=duckdb.connect(str(ROOT/'creator_revenue.duckdb'),read_only=True)
checks={
'win_rate':'select sum(won_count)::double/nullif(sum(closed_count),0) from marts.metric_sales_outcomes',
'average_sales_cycle':'select avg(days_to_close) from marts.metric_sales_outcomes',
'pipeline_coverage':'select sum(targeted_pipeline_usd)/nullif(sum(remaining_target_usd),0) from marts.fct_pipeline_coverage_daily where pipeline_date=(select max(pipeline_date) from marts.fct_pipeline_coverage_daily)',
'net_revenue_retention':'select sum(retained_mrr_usd)/nullif(sum(previous_mrr_usd),0) from marts.fct_mrr_movements where month_start=(select max(month_start) from marts.fct_mrr_movements)'
}
report={}
for metric,sql in checks.items():
    result=engine.explain(MetricFlowQueryRequest.create(metric_names=[metric]))
    generated=result.sql_statement.sql
    actual=con.execute(generated).fetchall()[0][0]
    expected=con.execute(sql).fetchall()[0][0]
    assert abs(float(actual)-float(expected))<1e-8,(metric,actual,expected)
    report[metric]={'metricflow':float(actual),'independent_sql':float(expected),'generated_sql':generated}
    print(metric,actual)
out=ROOT/'docs/validation/metric_checks.json';out.write_text(json.dumps(report,indent=2)+'\n');con.close()
