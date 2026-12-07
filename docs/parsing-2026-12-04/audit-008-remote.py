import subprocess,os,json
from pathlib import Path
v={}
for l in Path('/home/bobryshevmy/ex-parser/db.env').read_text().splitlines():
 if '=' in l and not l.startswith('#'):
  k,z=l.split('=',1);v[k]=z.strip().strip(chr(34)+chr(39))
e=os.environ.copy()
for a,b in [('DB_HOST','PGHOST'),('DB_PORT','PGPORT'),('DB_NAME','PGDATABASE'),('DB_USER','PGUSER'),('DB_PASS','PGPASSWORD')]:e[b]=v[a]
e['PGOPTIONS']='-c default_transaction_read_only=on -c statement_timeout=60000'

from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
import time
root=Path('/home/bobryshevmy/ex-parser/full-snapshot_04_12/work_04_12/reports')
# Только SELECT: промежуточные результаты сохраняются в файлы отчёта, таблицы не изменяются.
e['PGHOST']='10.251.232.53'
e['PGOPTIONS']='-c default_transaction_read_only=on -c statement_timeout=3600000 -c max_parallel_workers_per_gather=0 -c work_mem=64MB -c jit=off -c application_name=audit_008_loss_04_12'
ranges=[('00000000-0000-0000-0000-000000000000','40000000-0000-0000-0000-000000000000'),('40000000-0000-0000-0000-000000000000','80000000-0000-0000-0000-000000000000'),('80000000-0000-0000-0000-000000000000','c0000000-0000-0000-0000-000000000000'),('c0000000-0000-0000-0000-000000000000',None)]
jobs=[('rsl01',i,lo,hi) for i,(lo,hi) in enumerate(ranges)]+[(s,0,None,None) for s in ['rsl02','rsl03','rsl06','rsl07']]
started=datetime.now(timezone.utc).isoformat()
def run(job):
 schema,shard,lo,hi=job
 where="b.accepted AND b.library_code='%s'"%schema.upper()
 if lo:where+=" AND b.id>='%s'::uuid"%lo
 if hi:where+=" AND b.id<'%s'::uuid"%hi
 q=f"""WITH cells AS MATERIALIZED (
 SELECT b.id,b.system_number,CASE b.format WHEN 'SE' THEN 'CR' ELSE b.format END fmt,
 f.ordinality::int-1 field_index,p.pos,substring(f.value->>'value' from p.pos+1 for 1) original
 FROM import_04_12.bib_records b
 CROSS JOIN LATERAL jsonb_array_elements(b.fields) WITH ORDINALITY f(value,ordinality)
 CROSS JOIN LATERAL unnest(CASE b.format WHEN 'BK' THEN ARRAY[29,30,31,33] WHEN 'CR' THEN ARRAY[19,29,33,34] WHEN 'SE' THEN ARRAY[19,29,33,34] WHEN 'MP' THEN ARRAY[25,31] WHEN 'MU' THEN ARRAY[18,19,20] WHEN 'CF' THEN ARRAY[26] WHEN 'VM' THEN ARRAY[33,34] ELSE ARRAY[]::int[] END) p(pos)
 WHERE {where} AND f.value->>'code'='008' AND jsonb_typeof(f.value->'value')='string'
 AND length(f.value->>'value')>p.pos AND substring(f.value->>'value' from p.pos+1 for 1) NOT IN ('^',' ','|')
 ), compared AS MATERIALIZED (
 SELECT c.*,d.id IS NOT NULL present,
 CASE WHEN d.fields->c.field_index->>'code'='008' THEN substring(d.fields->c.field_index->>'value' from c.pos+1 for 1) END actual
 FROM cells c LEFT JOIN {schema}.documents d ON d.id=c.id
 ) SELECT grouping(fmt,pos,original,actual) grouping,fmt,pos,original,actual,
 count(*)::text source_cells,count(DISTINCT id)::text source_records,
 count(*) FILTER(WHERE present AND actual='|')::text overwritten_cells,
 count(DISTINCT id) FILTER(WHERE present AND actual='|')::text affected_records,
 min(lpad(system_number::text,9,'0')) FILTER(WHERE present AND actual='|') example_aleph_id
 FROM compared GROUP BY GROUPING SETS ((fmt,pos,original,actual),(fmt),()) ORDER BY grouping,fmt,pos,original,actual"""
 t=time.monotonic()
 r=subprocess.run(['psql','-XqAt','--set','ON_ERROR_STOP=1','-c',"SELECT coalesce(json_agg(t),'[]'::json) FROM ("+q+") t"],env=e,capture_output=True,text=True)
 out={'schema':schema,'shard':shard,'startedAt':started,'elapsedSeconds':round(time.monotonic()-t,2),'exit':r.returncode,'error':r.stderr,'sql':q,'rows':json.loads(r.stdout) if r.returncode==0 else None}
 (root/f'008-loss-{schema}-{shard}_04_12.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:out[k] for k in ['schema','shard','elapsedSeconds','exit','error']}),flush=True)
 return out
with ThreadPoolExecutor(max_workers=4) as pool:out=list(pool.map(run,jobs))
report={'startedAt':started,'finishedAt':datetime.now(timezone.utc).isoformat(),'source':'import_04_12.bib_records','targets':'current tenants without suffix','jobs':out}
(root/'008-loss-audit_04_12.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('AUDIT_FINISHED',flush=True)
