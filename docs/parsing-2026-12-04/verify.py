"""Сохраняет результаты SELECT для отчёта, не читает DAT и не меняет БД.
DOC-PREVIEW:/docs/parsing-2026-12-04/validation.md#queries
"""
import hashlib,json,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
queries={f.stem:'\n'.join(line for line in f.read_text().splitlines() if not line.startswith('--')).strip().rstrip(';') for f in sorted((root/'queries').glob('*.sql'))}
remote=r'''
import subprocess,os,json,time
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
values={}
for line in Path('/home/bobryshevmy/ex-parser/db.env').read_text().splitlines():
 if '=' in line and not line.startswith('#'):
  k,v=line.split('=',1);values[k.strip()]=v.strip().strip('"\x27')
env=os.environ.copy()
for key,target in [('DB_HOST','PGHOST'),('DB_PORT','PGPORT'),('DB_NAME','PGDATABASE'),('DB_USER','PGUSER'),('DB_PASS','PGPASSWORD')]:env[target]=values[key]
env['PGOPTIONS']='-c default_transaction_read_only=on -c statement_timeout=600000 -c application_name=report_04_12 -c max_parallel_workers_per_gather=0 -c work_mem=32MB -c jit=off'
def execute(item):
 name,sql=item;started=time.monotonic()
 result=subprocess.run(['psql','-X','-q','-A','-t','--set','ON_ERROR_STOP=1','-c',"SELECT coalesce(json_agg(t),'[]'::json) FROM ("+sql+") t"],env=env,capture_output=True,text=True)
 try:data=json.loads(result.stdout)
 except json.JSONDecodeError:data=None
 return name,{'sql':sql,'exit':result.returncode,'error':result.stderr,'data':data,'elapsedSeconds':round(time.monotonic()-started,3)}
with ThreadPoolExecutor(max_workers=3) as pool:out=dict(pool.map(execute,queries.items()))
print(json.dumps({'collectedAt':datetime.now(timezone.utc).isoformat(),'database':'abis-service-v3','readOnly':True,'queries':out},ensure_ascii=False,indent=2))
'''
remote='queries='+repr(queries)+'\n'+remote
result=subprocess.run(['ssh','-i','/Users/macm1/.ssh/id_ed25519_gitlab_rgb','-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','ConnectTimeout=15','bobryshevmy@10.251.232.53','python3 -'],input=remote,capture_output=True,text=True,check=True)
data=json.loads(result.stdout)
for name,value in data['queries'].items():value['sqlSha256']=hashlib.sha256(value['sql'].encode()).hexdigest()
(root/'checks.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
for name,value in data['queries'].items():print(name,value['exit'],value['elapsedSeconds'],len(value['data'] or []))
if any(v['exit']!=0 for v in data['queries'].values()):raise SystemExit('Some read-only checks failed; inspect checks.json')
