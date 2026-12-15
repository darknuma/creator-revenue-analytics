"""Run destructive fixture experiments in a disposable project, never against user data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import json
import os
import shutil
import subprocess
import sys
import duckdb

ROOT = Path(__file__).resolve().parents[1]
DBT = Path(sys.executable).parent / 'dbt'

def main():
    report = {}
    with TemporaryDirectory(prefix='creator-validation-') as temp:
        work = Path(temp)
        for name in ('models', 'macros', 'snapshots', 'tests', 'data', 'scripts'):
            shutil.copytree(ROOT / name, work / name)
        for name in ('dbt_project.yml', 'profiles.yml', 'packages.yml', 'package-lock.yml'):
            shutil.copy2(ROOT / name, work / name)
        (work / 'dbt_packages').symlink_to(ROOT / 'dbt_packages', target_is_directory=True)
        env = dict(os.environ, DBT_DATABASE_PATH=str(work / 'validation.duckdb'))
        def run(*args):
            result = subprocess.run(args, cwd=work, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(result.stdout[-12000:])
            return result.stdout
        run(str(DBT), 'build', '--profiles-dir', '.')
        path = work / 'data/raw/commerce/orders.csv'
        with path.open() as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames
            rows = list(reader)
        # Pick old orders; changes arrive behind the table's global watermark.
        con = duckdb.connect(str(work / 'validation.duckdb'))
        ids = [r[0] for r in con.execute("select order_id from marts.fct_orders where status='completed' and _loaded_at < timestamp '2025-01-01' order by order_id limit 3").fetchall()]
        old = {r[0]: r[1] for r in con.execute('select order_id, _loaded_at from marts.fct_orders').fetchall()}
        con.close()
        from datetime import timedelta
        extra=[]
        for i,order_id in enumerate(ids):
            row = next(dict(r) for r in rows if r['order_id']==order_id)
            row['status']='refunded'
            row['_loaded_at']=str(old[order_id] + timedelta(days=7))
            extra.append(row)
        # A genuinely new order also has an old load date.
        new = dict(extra[0], order_id='ord_validation_late_new', status='completed')
        extra.append(new)
        # Equal load timestamp / changed payload checks deterministic tie replay.
        tie = dict(extra[1], platform_fee_cents=str(int(extra[1]['platform_fee_cents'])+1))
        extra.append(tie)
        with path.open('a', newline='') as f:
            csv.DictWriter(f, fieldnames=fields).writerows(extra)
        run(str(DBT),'run','--profiles-dir','.','--select','fct_orders')
        con=duckdb.connect(str(work/'validation.duckdb'))
        changed=con.execute("select count(*) from marts.fct_orders where order_id in (?, ?, ?) and status='refunded'",ids).fetchall()[0][0]
        assert changed==3, changed
        assert con.execute("select count(*) from marts.fct_orders where order_id='ord_validation_late_new'").fetchall()[0][0]==1
        con.execute('create table incremental_result as select * from marts.fct_orders')
        con.close()
        run(str(DBT),'run','--profiles-dir','.','--select','fct_orders')
        con=duckdb.connect(str(work/'validation.duckdb'))
        diff_sql='''select count(*) from ((select * from incremental_result except all select * from marts.fct_orders)
            union all (select * from marts.fct_orders except all select * from incremental_result))'''
        assert con.execute(diff_sql).fetchall()[0][0]==0
        con.close()
        run(str(DBT),'run','--profiles-dir','.','--select','fct_orders','--full-refresh')
        con=duckdb.connect(str(work/'validation.duckdb'))
        differences=con.execute(diff_sql).fetchall()[0][0]
        assert differences==0,differences
        report['incremental']={'appended_deliveries':len(extra),'late_updates_applied':changed,'new_order_applied':True,'equal_timestamp_tie_checked':True,'idempotent':True,'full_refresh_differing_rows':differences}
        before=con.execute('select count(*) from snapshots.deals_snapshot').fetchall()[0][0]
        con.close()
        run(sys.executable,'scripts/generate_data.py','--seed','7','--scale','0.2')
        run(str(DBT),'snapshot','--profiles-dir','.')
        con=duckdb.connect(str(work/'validation.duckdb'))
        after,active,expired=con.execute('select count(*), count(*) filter(where dbt_valid_to is null), count(*) filter(where dbt_valid_to is not null) from snapshots.deals_snapshot').fetchall()[0]
        duplicate=con.execute('select count(*) from (select deal_id from snapshots.deals_snapshot where dbt_valid_to is null group by deal_id having count(*)>1)').fetchall()[0][0]
        assert after>before and expired>0 and active==520 and duplicate==0
        report['snapshot']={'before_versions':before,'after_versions':after,'active_versions':active,'expired_versions':expired,'multiple_active_ids':duplicate,'second_seed':7,'second_scale':0.2}
        # Replay the same source: a check snapshot must not manufacture new versions.
        con.close()
        run(str(DBT),'snapshot','--profiles-dir','.')
        con=duckdb.connect(str(work/'validation.duckdb'))
        assert con.execute('select count(*) from snapshots.deals_snapshot').fetchall()[0][0]==after
        report['snapshot']['unchanged_replay_idempotent']=True
        con.close()
    out=ROOT/'docs/validation/production_checks.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
