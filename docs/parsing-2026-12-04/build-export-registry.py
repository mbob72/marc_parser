"""Собирает реестр и ZIP из сохранённых SELECT-результатов, проверяя единицы и баланс.
DOC-PREVIEW:/docs/parsing-2026-12-04/export-registry.md#reproduce
"""
import csv,gzip,hashlib,io,json,re,zipfile
from collections import Counter,defaultdict
from pathlib import Path
root=Path(__file__).resolve().parent
repo=root.parents[1]
raw=repo/'artifacts/parsing-2026-12-04/raw'
outdir=raw.parent;outdir.mkdir(parents=True,exist_ok=True)
specs=json.loads((root/'export-specs.json').read_text())
specs=[s for s in specs if s['name']!='item-own-rules']
specs.append({'name':'auth-rejected','title':'НЗ: ошибки MARC','expected':3,'unit':'физические НЗ','note':'RSL11: 1 DR-E2; 1 DR-E2+DF-G3; 1 SF-G4. Три разные записи, не четыре отдельных отказа.'})
status=json.loads((root/'status-inputs-evidence.json').read_text())
extras=[('excel-conflicts','Excel статусов: конфликтующие повторы',status['conflicts'],12,'баркоды','На листе ПО действовало правило последней корректной строки по каждому полю; различающиеся исходные строки сохранены.'),('excel-locations','Excel статусов: неполный ТМП',status['locations'],5,'строки Excel','Неверный ТМП не заменял рассчитанное местоположение. Баркод — ключ поиска ЕХ, не Z30_REC_KEY.')]
for name,title,items,count,unit,note in extras:
 rows=[{'file':'ЕХ_261204.xlsx','key':x['barcode'],'key_name':'barcode',**{k:v for k,v in x.items() if k!='barcode'}} for x in items]
 (raw/(name+'.json.gz')).write_bytes(gzip.compress(json.dumps({'name':name,'exit':0,'count':len(rows),'rows':rows},ensure_ascii=False).encode(),mtime=0))
 specs.append(dict(name=name,title=title,expected=count,unit=unit,note=note))

catalog=[]
def number(value):
    return format(value, ',').replace(',', ' ')
def tsv(columns,rows):
 buffer=io.StringIO(newline='');w=csv.writer(buffer,delimiter='\t',lineterminator='\n');w.writerow(columns);w.writerows(rows)
 return buffer.getvalue().encode('utf-8-sig')
for spec in specs:
 name=spec['name'];result=json.loads(gzip.decompress((raw/(name+'.json.gz')).read_bytes()))
 assert result['exit']==0,(name,result.get('error'))
 rows=result['rows'];n=len(rows)
 if spec['expected'] is not None:assert n==spec['expected'],(name,n,spec['expected'])
 files=defaultdict(list);missing=[];reasons=Counter()
 for row in rows:
  assert row.get('file'),(name,row)
  if row.get('key') is None or row.get('key')=='':missing.append(row)
  else:assert isinstance(row['key'],str);files[row['file']].append(row)
  reason=row.get('reasons',row.get('reason'))
  if name=='status-gaps':reason=['missing_store' if row['missing_store'] else '', 'missing_status' if row['missing_status'] else ''];reason=[x for x in reason if x]
  if reason is not None:reasons[' + '.join(reason) if isinstance(reason,list) else reason]+=1
 assert sum(map(len,files.values()))+len(missing)==n
 archive=outdir/(name+'.zip')
 readme=f"{spec['title']}\nСрез 04.12.2026. {n} — {spec['unit']}.\n\n{spec['note']}\n\nФайлы *.dat.tsv разделены по исходному DAT; имя исходного файла не повторяется в каждой строке. Ключи и ведущие нули сохранены буквально. Импортируйте столбцы в Excel как текст. Повторы не удалены: одна строка соответствует единице карточки, а не обязательно уникальному ключу.\n\nZ00_DOC_NUMBER — девятизначный ID исходной записи Алефа; Z30_REC_KEY — полный ключ ЕХ (не номер БЗ); Z103_REC_KEY — полный ключ исходной строки связи, не Z103_REC_KEY_1. В карточке AUT missing сохраняются также библиотека и номер НЗ. Для Excel ключом служит barcode.\n\nАдресованных ключом строк: {n-len(missing)}; без читаемого ключа: {len(missing)}. Последние находятся в unaddressable.tsv и идентифицируются только физическим происхождением; ключ не угадан. details.json содержит диагностику и происхождение всех {n} строк.\n"
 with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  z.writestr('README.txt',readme)
  for file,group in sorted(files.items()):
   key_name=group[0]['key_name'];assert all(x['key_name']==key_name for x in group)
   cols=[key_name]
   if name=='aut-missing':cols+=['authority_library','authority_number']
   z.writestr(file+'.tsv',tsv(cols,[[x['key']]+([x['authority_library'],x['authority_number']] if name=='aut-missing' else []) for x in group]))
  if missing:z.writestr('unaddressable.tsv',tsv(['source_file','source_line_or_record','fragment','byte_offset','byte_length'],[[x['file'],x.get('source_line',x.get('source_record_index',x.get('source_record'))),x.get('fragment'),x.get('byte_offset'),x.get('byte_length')] for x in missing]))
  z.writestr('details.json',json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
 entry={**spec,'count':n,'addressableRows':n-len(missing),'unaddressableRows':len(missing),'files':{k:len(v) for k,v in sorted(files.items())},'reasons':dict(sorted(reasons.items())),'archive':str(archive.relative_to(repo)),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}
 if name=='aut-format':entry['uniqueBibliographicRecords']=len({(x['file'],x['key']) for x in rows});assert entry['uniqueBibliographicRecords']==3666
 if name=='aut-missing':entry['uniqueMissingAuthorities']=len({(x['authority_library'],x['authority_number']) for x in rows});assert entry['uniqueMissingAuthorities']==34
 catalog.append(entry)
# Отказы собственных правил не смешиваются с отложенными ЕХ.
control=json.loads(gzip.decompress((raw/'item-own-rules.json.gz').read_bytes()))
assert control['exit']==0
own_failures=sum(int(x['rows']) for x in control['rows'] if x['reasons'])
assert own_failures==0,control
catalog.sort(key=lambda c: (-c['count'], c['name']))
(root/'export-manifest.json').write_text(json.dumps({'snapshot':'2026-12-04','collection':json.loads((raw/'manifest.json').read_text()),'archives':catalog,'ownRuleChecks':control['rows']},ensure_ascii=False,indent=2)+'\n')
lines=['# Реестр проблем и выгрузок — срез 04.12.2026','','[Общий отчёт](README.md) · [Диагностика](validation.md) · [Манифест архивов и SHA-256](export-manifest.json)','','Реестр описывает исключения исходного среза и решения фактической загрузки. Количества БЗ, ЕХ, вхождений, кандидатов и направлений относятся к разным стадиям и не складываются. Пустые MARC fields и согласованные финальные преобразования отмечены отдельно.','','Готовые ZIP-выгрузки включены в репозиторий в `artifacts/parsing-2026-12-04`; ссылки работают как локально, так и при просмотре отчёта на GitHub. Промежуточные сырые SELECT-результаты в Git не включены. Старые ссылки и файлы среза 24.11 не использованы в качестве выгрузок 04.12. Таблица и карточки отсортированы по убыванию количества; единицы разных стадий при этом остаются различными.','','| Карточка | Количество | Единица | Выгрузка |','|---|---:|---|---|']
for c in catalog:lines.append(f"| [{c['title']}](#{c['name']}) | {number(c['count'])} | {c['unit']} | [ZIP](../../{c['archive']}) |")
lines+=['','## Как искать в Алефе','','- Для Z00 — `Z00_DOC_NUMBER` и библиотека, определяемая исходным DAT. Для НЗ это физический ID исходного Z00, а не автоматически MARC 001.','- Для Z30 — полный `Z30_REC_KEY`; первые 9 цифр ADM и следующие 6 номера ЕХ можно выделять только у ключа из 15 цифр.','- Для Z103 — буквальный полный `Z103_REC_KEY`. Пробелы не удаляются; `Z103_REC_KEY_1` сохранён в details.json как отдельный адрес.','- Основной TSV содержит только поисковые идентификаторы; причины и физическое происхождение — в details.json. Для AUT missing в TSV указаны обе стороны пары.','- В `unaddressable.tsv` попадают только строки с нечитаемым/отсутствующим буквальным ключом. Там указан физический адрес; придуманного ID нет.','- Повторы ключей сохранены, чтобы число строк совпадало с единицей карточки. Не считайте их автоматически разными БЗ или ЕХ.','','Нормальный REL с единственной причиной `item_not_found` и логические несовпадения LNK при переборе ITM × ЕХ в реестр не включены.']
for c in catalog:
 lines += ['',f'<a id="{c["name"]}"></a>','',f'## {c["title"]}','',f"**{number(c['count'])} — {c['unit']}.** {c['note']}",'',f"[Скачать ZIP](../../{c['archive']}) · "+(f"[SELECT](export-queries/{c['name']}.sql)" if (root/'export-queries'/(c['name']+'.sql')).exists() else '[Сохранённая диагностика](status-inputs-evidence.json)' if c['name'].startswith('excel') else '[Сохранённая диагностика НЗ](evidence.json)'),'',f"Строк с поисковым ключом: {number(c['addressableRows'])}; с физическим адресом вместо ключа: {number(c['unaddressableRows'])}."]
 if c['reasons']:
  lines+=['','| Точная комбинация причин | Количество |','|---|---:|']+[f'| `{reason}` | {number(n)} |' for reason,n in c['reasons'].items()]
 lines+=['',f"Размер ZIP: {number(c['bytes'])} байт. SHA-256: `{c['sha256']}`."]
lines+=['','## Прежние карточки без отказов в этом запуске','','| Прежняя категория | Отказов | Граница вывода |','|---|---:|---|','| НЗ: формат не AU | 0 | Нет в сохранённой диагностике подготовки RSL10/RSL11 |','| НЗ: число полей 001 | 0 | Нет в сохранённой диагностике этого запуска |','| БЗ: два LDR | 0 | Реальные две синтаксические ошибки вынесены в отдельную карточку |','| ЕХ: ORF + сочетание статусов / только статусы / только ORF | 0 | Проверки статусов отключены; это число отказов фактического запуска, не проверка чистоты исходных статусов |','| REL: собственные отказы ЕХ | 0 | Все собственные reasons пусты; не путать с 56 отложенными ЕХ и 568 кандидатами REL |','| БЗ–БЗ: несколько родителей UP | 0 | Не отклонялось текущими правилами; не заявление об отсутствии нескольких родителей |','','## Окончательные преобразования и последующая работа','','[008: условное и принудительное правило, точная разница](008-rule-comparison.md). По окончательному повторному указанию пользователя принудительные замены сохраняются. 9 791 910 БЗ и 27 062 124 содержательных символа — разница с прежним условным правилом, не текущие ошибки. Повторный проход 07.12 завершён в 10:16:20 МСК: в RSL01 исправлены 2 записи, все пять БЗ-тенантов соответствовали принудительному правилу; [квитанция](current-tenant-finals.json).','','Пропуски мэппинга и дефекты исходных записей перечислены для отдельной работы; эта выгрузка не исправляет исходные данные и не публикует отсутствующие сущности.','','<a id="reproduce"></a>','','## Воспроизведение и проверка файлов','','[collect-exports-remote.py](collect-exports-remote.py) выполняет SELECT четырьмя исполнителями с `default_transaction_read_only=on`, сохраняет результаты и читает только адресованные участки DAT для ключей отвергнутых строк. Секреты берутся из серверного db.env и не включаются в отчёт. Отказы SQL приводят к неполной квитанции и блокируют сборку архива.','','[build-export-registry.py](build-export-registry.py) проверяет ожидаемые количества, баланс адресованных/неадресованных строк, число БЗ AUT=3666, число отсутствующих НЗ=34, создаёт TSV/JSON/README в каждом ZIP, считает SHA-256 и сохраняет [манифест](export-manifest.json). ZIP-выгрузки, JSON-квитанции и SQL сохраняются в репозитории; промежуточный каталог raw исключён из Git.','']
(root/'export-registry.md').write_text('\n'.join(lines))
# Общий архив сохраняет отдельные ZIP без повторного сжатия.
with zipfile.ZipFile(outdir/'all-problem-exports_04_12.zip','w',compression=zipfile.ZIP_STORED) as z:
 for c in catalog:z.write(repo/c['archive'],Path(c['archive']).name)
 z.writestr('export-registry.md',(root/'export-registry.md').read_text().replace('../../artifacts/parsing-2026-12-04/',''));z.write(root/'export-manifest.json','export-manifest.json')
print('Created',len(catalog),'archives; rows',sum(c['count'] for c in catalog),'(mixed units; not a problem total)')
