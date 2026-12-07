"""Сводит непересекающиеся UUID-части аудита 008; БД не изменяет.
DOC-PREVIEW:/docs/parsing-2026-12-04/008-rule-comparison.md
"""
import json
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parent
report=json.loads((root/'008-loss-audit.json').read_text())
assert len(report['jobs'])==8
libraries=Counter();formats=Counter();characters=Counter();positions=Counter();cells=0;source_cells=0;examples=[]
for job in report['jobs']:
 assert job['exit']==0,job['error']
 total=[r for r in job['rows'] if r['grouping']==15]
 assert len(total)==1
 row=total[0]
 libraries[job['schema']]+=int(row['affected_records'])
 cells+=int(row['overwritten_cells']);source_cells+=int(row['source_cells'])
 for row in job['rows']:
  if row['grouping']==7:formats[row['fmt']]+=int(row['affected_records'])
  if row['grouping']==0 and row['actual']=='|':
   n=int(row['overwritten_cells']);characters[row['original']]+=n;positions[(row['fmt'],row['pos'],row['original'])]+=n
   if n:examples.append({'library':job['schema'],'format':row['fmt'],'position':row['pos'],'original':row['original'],'actual':'|','aleph_id':row['example_aleph_id']})
assert sum(characters.values())==cells
assert sum(formats.values())==sum(libraries.values())
summary={'startedAt':report['startedAt'],'finishedAt':report['finishedAt'],'affectedRecords':sum(libraries.values()),'overwrittenCharacters':cells,'sourceMeaningfulCharacters':source_cells,'byLibrary':dict(sorted(libraries.items())),'byFormat':dict(sorted(formats.items())),'byCharacter':dict(sorted(characters.items())),'byPosition':[{'format':f,'position':p,'character':c,'count':n} for (f,p,c),n in sorted(positions.items())],'examples':examples}
(root/'008-loss-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k not in ('byPosition','examples')},ensure_ascii=False,indent=2))
