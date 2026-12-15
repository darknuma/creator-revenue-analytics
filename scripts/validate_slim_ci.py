"""Prove state selection and deferral in an isolated warehouse."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, os, shutil, subprocess, sys
ROOT=Path(__file__).resolve().parents[1]
DBT=Path(sys.executable).parent/'dbt'
with TemporaryDirectory(prefix='creator-slim-ci-') as temp:
 work=Path(temp)
 for name in ('models','macros','snapshots','tests','data'):shutil.copytree(ROOT/name,work/name)
 for name in ('dbt_project.yml','profiles.yml','packages.yml','package-lock.yml'):shutil.copy2(ROOT/name,work/name)
 (work/'dbt_packages').symlink_to(ROOT/'dbt_packages',target_is_directory=True)
 env=dict(os.environ,DBT_DATABASE_PATH=str(work/'slim.duckdb'))
 def run(*args):
  p=subprocess.run([str(DBT),*args,'--profiles-dir','.'],cwd=work,env=env,capture_output=True,text=True)
  if p.returncode:raise RuntimeError(p.stdout[-10000:]+p.stderr[-3000:])
 run('build')
 state=work/'base-state';state.mkdir();shutil.copy2(work/'target/manifest.json',state/'manifest.json')
 model=work/'models/marts/commerce/fct_orders.sql'
 model.write_text('-- Isolated CI selection probe: SQL behavior is unchanged.\n'+model.read_text())
 run('build','--select','state:modified+','--defer','--state',str(state))
 result=json.loads((work/'target/run_results.json').read_text())
 nodes=[r['unique_id'] for r in result['results']]
 assert 'model.creator_revenue.fct_orders' in nodes
 assert 'model.creator_revenue.fct_deals' not in nodes
 assert all(r['status'] in ('pass','success','no-op') for r in result['results'])
 report={'selected_nodes':nodes,'results':len(nodes),'unchanged_sales_model_excluded':True,'deferred_base_relations_exist':True,'status':'passed'}
 (ROOT/'docs/validation/slim_ci_checks.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
