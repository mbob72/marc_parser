"""Читает сохранённые квитанции среза 04.12 без повторного разбора DAT.
DOC-PREVIEW:/docs/parsing-2026-12-04/validation.md#evidence
"""
import json
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path('/home/bobryshevmy/ex-parser/full-snapshot_04_12')
WORK = ROOT / 'work_04_12'

def compact(value):
    if isinstance(value, dict):
        return {k: compact(v) for k, v in value.items() if k not in ('batches', 'files') or not isinstance(v, list)}
    if isinstance(value, list):
        return [compact(v) for v in value]
    return value

files = [WORK/'state.json', WORK/'source-manifest.json', WORK/'profile.json']
files += sorted(WORK.glob('bib-*/manifest.json')) + sorted(WORK.glob('auth-*/manifest.json'))
files += sorted((WORK/'reports').glob('*.json'))
files += [WORK/'status/inputs_04_12.json', WORK/'compute-small_04_12/completed_04_12.json']
files += [ROOT/n for n in ['start-receipt_04_12.json','fast-finals-receipt_04_12.json','small-compute-receipt_04_12.json']]
out = {'collectedAt': datetime.now(timezone.utc).isoformat(), 'server':'10.251.232.53', 'work': str(WORK), 'artifacts':{}}
for file in files:
    if file.exists():
        try: data=json.loads(file.read_text())
        except json.JSONDecodeError: continue
        out['artifacts'][str(file.relative_to(ROOT))]=compact(data)
for file in sorted(WORK.glob('*/diagnostics.ndjson')):
    records=[json.loads(line) for line in file.open() if line.strip()]
    out['artifacts'][str(file.relative_to(ROOT))]={'messages':records}
phases=[]
for name in ['tenant-compute.log','tenant-compute-small.log']:
    for line in (WORK/'logs'/name).open():
        try: event=json.loads(line)
        except json.JSONDecodeError: continue
        if event.get('event') in ('four_phase_completed','eight_phase_completed','small_phase_completed','small_libraries_completed'):
            phases.append(event)
out['computePhases']=phases
print(json.dumps(out,ensure_ascii=False,indent=2))
