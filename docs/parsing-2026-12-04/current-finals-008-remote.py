import subprocess,os,json
from pathlib import Path
v={}
for l in Path('/home/bobryshevmy/ex-parser/db.env').read_text().splitlines():
 if '=' in l and not l.startswith('#'):
  k,z=l.split('=',1);v[k]=z.strip().strip(chr(34)+chr(39))
e=os.environ.copy()
for a,b in [('DB_HOST','PGHOST'),('DB_PORT','PGPORT'),('DB_NAME','PGDATABASE'),('DB_USER','PGUSER'),('DB_PASS','PGPASSWORD')]:e[b]=v[a]
e['PGOPTIONS']='-c default_transaction_read_only=on -c statement_timeout=60000'

field_function="CREATE OR REPLACE FUNCTION pg_temp.project_008_04_12(f jsonb,fmt text) RETURNS jsonb LANGUAGE plpgsql IMMUTABLE AS $body$\nDECLARE positions integer[]; position integer; value text;\nBEGIN\n IF f->>'code' IS DISTINCT FROM '008' THEN RETURN f; END IF;\n positions:=CASE fmt WHEN 'BK' THEN ARRAY[29,30,31,33] WHEN 'CR' THEN ARRAY[19,29,33,34] WHEN 'MP' THEN ARRAY[25,31] WHEN 'MU' THEN ARRAY[18,19,20] WHEN 'CF' THEN ARRAY[26] WHEN 'VM' THEN ARRAY[33,34] ELSE NULL END;\n IF positions IS NULL THEN RETURN f; END IF;\n IF jsonb_typeof(f->'value') IS DISTINCT FROM 'string' THEN RAISE EXCEPTION 'Invalid non-string 008 requires review'; END IF;\n value:=f->>'value';\n IF length(value)<40 THEN value:=rpad(value,40,'|'); END IF;\n FOREACH position IN ARRAY positions LOOP value:=overlay(value placing '|' from position+1 for 1); END LOOP;\n RETURN jsonb_set(f,'{value}',to_jsonb(value),false);\nEND $body$"

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import time
e['PGHOST']='10.251.232.53'
e['PGOPTIONS']='-c statement_timeout=1200000 -c lock_timeout=5000 -c max_parallel_workers_per_gather=0 -c work_mem=32MB -c jit=off'
rules={'BK':[29,30,31,33],'CR':[19,29,33,34],'MP':[25,31],'MU':[18,19,20],'CF':[26],'VM':[33,34]}
bad="format='SE' OR EXISTS(SELECT 1 FROM jsonb_array_elements(fields) f WHERE f->>'code'='008' AND CASE format "+' '.join("WHEN '%s' THEN jsonb_typeof(f->'value') IS DISTINCT FROM 'string' OR length(f->>'value')<40 OR "%fmt+' OR '.join("substring(f->>'value' from %d for 1) IS DISTINCT FROM '|'"%(i+1) for i in pos) for fmt,pos in rules.items())+' ELSE false END)'
ranges=[('00000000-0000-0000-0000-000000000000','40000000-0000-0000-0000-000000000000'),('40000000-0000-0000-0000-000000000000','80000000-0000-0000-0000-000000000000'),('80000000-0000-0000-0000-000000000000','c0000000-0000-0000-0000-000000000000'),('c0000000-0000-0000-0000-000000000000',None)]
jobs=[('rsl01',i,lo,hi) for i,(lo,hi) in enumerate(ranges)]+[(s,0,None,None) for s in ['rsl02','rsl03','rsl06','rsl07']]
started=datetime.now(timezone.utc).isoformat()
root=Path('/home/bobryshevmy/ex-parser/full-snapshot_04_12/work_04_12/reports')
def query(q):
 r=subprocess.run(['psql','-XqAt','--set','ON_ERROR_STOP=1','-c',q],env=e,capture_output=True,text=True)
 if r.returncode:raise RuntimeError(r.stderr)
 return json.loads(r.stdout)
def run(job):
 schema,shard,lo,hi=job
 where='true'
 if lo:where+=" AND id>='%s'::uuid"%lo
 if hi:where+=" AND id<'%s'::uuid"%hi
 t=time.monotonic()
 out={'schema':schema,'shard':shard,'status':'running','updated':0}
 try:
  out['before']=query(f"SELECT json_build_object('checked',count(*),'se',count(*) FILTER(WHERE format='SE'),'invalid',count(*) FILTER(WHERE {bad})) FROM {schema}.documents WHERE {where}")
  if out['before']['invalid']:
   q='BEGIN;'+field_function+f";WITH changed AS (UPDATE {schema}.documents d SET format=CASE WHEN format='SE' THEN 'CR' ELSE format END,fields=(SELECT jsonb_agg(pg_temp.project_008_04_12(f.value,CASE WHEN d.format='SE' THEN 'CR' ELSE d.format END) ORDER BY f.ordinality) FROM jsonb_array_elements(d.fields) WITH ORDINALITY f(value,ordinality)) WHERE ({where}) AND ({bad}) RETURNING id,format,fields) SELECT json_build_object('updated',count(*),'remaining_invalid',count(*) FILTER(WHERE {bad})) FROM changed;COMMIT;"
   fixed=query(q);out['updated']=fixed['updated'];assert fixed['remaining_invalid']==0
  out['status']='completed'
 except Exception as x:out['status']='failed';out['error']=str(x)
 out['elapsedSeconds']=round(time.monotonic()-t,2)
 (root/f'current-tenant-finals-{schema}-{shard}_04_12.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(out,ensure_ascii=False),flush=True)
 return out
with ThreadPoolExecutor(max_workers=4) as pool:out=list(pool.map(run,jobs))
report={'startedAt':started,'finishedAt':datetime.now(timezone.utc).isoformat(),'workers':4,'targets':'current tenants without suffix','initialRsl01Correction':{'id':'3338fc01-dc7e-4c0f-8604-14d11c65d1cd','updated':1},'status':'completed' if all(x['status']=='completed' for x in out) else 'failed','jobs':out}
(root/'current-tenant-finals_04_12.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('FINISHED',report['status'],flush=True)
