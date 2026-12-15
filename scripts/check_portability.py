"""Static translation experiment only; does not claim cloud execution."""
from pathlib import Path
import json
import sqlglot
from sqlglot.errors import ErrorLevel
ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'target/manifest.json').read_text())
report={'scope':'Static SQLGlot transpilation of compiled project models. No BigQuery/Snowflake execution or credentials.', 'dialects':{}}
for dialect in ('bigquery','snowflake'):
 passed=[]; failed=[]
 for n in manifest['nodes'].values():
  if n['resource_type']!='model' or n['package_name']!='creator_revenue':continue
  path=ROOT/'target/compiled/creator_revenue'/n['original_file_path']
  try:
   sqlglot.transpile(path.read_text(),read='duckdb',write=dialect,unsupported_level=ErrorLevel.RAISE)
   passed.append(n['name'])
  except Exception as e:failed.append({'model':n['name'],'error':str(e)})
 report['dialects'][dialect]={'translated_models':len(passed),'failed_models':failed}
(ROOT/'docs/validation/portability_checks.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
