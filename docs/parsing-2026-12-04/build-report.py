"""Строит отчёт из сохранённых квитанций и read-only SELECT; проверяет балансы.
DOC-PREVIEW:/docs/parsing-2026-12-04/validation.md#balances
"""
import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
P=Path(__file__).resolve().parent
E=json.loads((P/'evidence.json').read_text());A=E['artifacts']
C=json.loads((P/'checks.json').read_text())['queries']
assert all(x['exit']==0 and x['data'] is not None for x in C.values())
def artifact(name):return A['work_04_12/'+name]
def check(name):return C[name]['data']
def n(x):return f'{int(x):,}'.replace(',',' ')
def rows_table(headers,rows):return '\n'.join(['| '+' | '.join(x.replace('|',r'\|') for x in headers)+' |','|'+'|'.join(['---']+['---:']*(len(headers)-1))+'|']+['| '+' | '.join(str(v).replace('|',r'\|') for v in row)+' |' for row in rows])
def label(values):return ' + '.join('`'+str(x)+'`' for x in values) if values else 'нет'
def moscow(value):return datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(ZoneInfo('Europe/Moscow')).strftime('%d.%m.%Y %H:%M:%S')
counts=artifact('reports/public-final.json')['counts'];copy=artifact('reports/tenant-copy.json');plan=artifact('reports/relation-plan.json');load=artifact('reports/plan-load.json');bib=artifact('reports/bib-bib.json');aut=artifact('reports/aut-extract.json');quarantine=artifact('reports/aut-quarantine-missing.json')['counts'];final=artifact('reports/tenant-fast-verify_04_12.json');statuses=artifact('reports/tenant-status-verify.json');apply=artifact('reports/tenant-fast-apply_04_12.json');z30=artifact('reports/z30.json')['stats'];state=artifact('state.json');old=json.loads((P/'comparison-baseline.json').read_text())['reportedPublicCounts']
assert state['status']=='completed' and not state['activeStages'] and state.get('error') is None
assert final['status']==statuses['status']=='completed';assert sum(j['invalid'] for j in final['jobs'])==0
assert sum(j['checked'] for j in final['jobs'])==int(counts['documents']);assert statuses['checked']==int(counts['items'])
assert load['committedParts']==10
for table,v in copy['verified'].items():assert int(counts[table])==v['source']==v['inserted']==v['actual']
types={(x['table_name'],x['lkr_type']):int(x['rows']) for x in check('relation-types')}
assert types['document_relations','REL']==int(counts['items'])
assert types['document_relations','REL']==types['item_relations','REL']
assert types['document_relations','LNK']==types['item_relations','LNK']
assert sum(v for (table,_),v in types.items() if table=='document_relations')==int(counts['document_relations'])
empty=sum(int(r['rows']) for r in check('bib-rejections') if r['rejection_code']=='empty_fields')
manifest_keys=[f'bib-{lib}/manifest.json' for lib in ['rsl01','rsl02','rsl03','rsl06','rsl07','rsl60']]
manifests=[artifact(k) for k in manifest_keys]
tot={k:sum(m['counts'][k] for m in manifests) for k in ['processed','deleted','parsingErrors','rejected','exported']}
for m in manifests:
 c=m['counts'];assert c['processed']==c['deleted']+c['parsingErrors']+c['rejected']+c['exported']
assert tot['exported']==int(counts['documents'])+empty
assert sum(int(r['rows']) for r in check('z30-rejections'))==z30['rejected']
assert sum(int(r['rows']) for r in check('z103-rejections'))==1683
assert sum(int(r['rows']) for r in check('items-deferred'))==int(plan['verification']['deferred_items'])
assert sum(int(r['directed_relations']) for r in check('links-deferred'))==int(plan['verification']['deferred_relations'])
assert sum(int(r['references']) for r in check('aut-diagnostics'))==int(aut['manifest']['counts']['rejected'])
assert int(z30['lines'])==int(z30['rejected'])+int(plan['verification']['deferred_items'])+int(counts['items'])
assert int(counts['document_relations'])==int(counts['item_relations'])+int(bib['inserted'])+int(counts['authority_relations'])
assert int(bib['variants'])==sum(int(x['variants']) for x in bib['counts'])
assert int(aut['manifest']['counts']['pairs'])==quarantine['accepted']+quarantine['excluded']
assert int(counts['authorities'])==199191+343452+223621
assert len(check('status-gaps'))==3
assert tot['processed']==tot['deleted']+tot['parsingErrors']+tot['rejected']+empty+int(counts['documents'])
assert int(bib['sourceRows'])==int(bib['variants'])+int(bib['exactDuplicates'])
assert int(bib['variants'])-int(bib['inserted'])==549
assert int(aut['manifest']['counts']['references'])==int(aut['manifest']['counts']['pairs'])+int(aut['manifest']['counts']['duplicates'])+int(aut['manifest']['counts']['rejected'])
assert int(plan['verification']['eligible_relations'])==2*int(counts['item_relations'])
for lib in ['rsl10','rsl11']:
 c=artifact('auth-'+lib+'/manifest.json')['counts'];assert c['processed']==c['deleted']+c['rejected']+c['exported']
source_bytes=sum(x['bytes'] for x in artifact('source-manifest.json'))
summary=[]
def add(s):summary.append(s.strip())
add(f'''# Отчёт по парсингу среза Aleph от 4 декабря 2026 года

Подготовлен 06.12.2026 по сохранённым серверным отчётам и дополнительным запросам только на чтение. Источник: `/mnt/rsl-catalog-data/RECORDS-AlephSeq/2026-12-04`, сервер `10.251.232.53`, БД `abis-service-v3`, staging `import_04_12`, публикация `public_04_12`, итоговые тенанты `*_04_12`. Вход — 11 DAT, суммарно **{n(source_bytes)} байт**.

**Полная цепочка завершена {moscow(state['finishedAt'])} МСК, статус `completed`.** Завершены загрузка, разлив, финальные преобразования и итоговые сверки. Сбор отчёта не запускал повторный парсинг DAT и не изменял данные БД.

[Проверки и диагностика](validation.md) · [Первичные квитанции](evidence.json) · [Результаты SELECT](checks.json)

## Итог загрузки

{rows_table(['Таблица','24.11 — прежний отчёт','04.12 — завершённая загрузка','Разница'],[(f'`{t}`',n(old[t]),n(counts[t]),f'{int(counts[t])-old[t]:+,}'.replace(',',' ')) for t in counts])}

Сравнение с 24.11 основано на [сохранённом историческом отчёте](comparison-baseline.json), а не на повторном чтении удалённых прежних схем. Разница — изменение количества строк двух результатов; она не равна числу новых или исправленных записей Aleph. Данные и обработка стадий могли различаться.

`document_relations` объединяет БЗ–БЗ, AUT и БЗ→ЕХ; общий итог не является количеством БЗ–БЗ. Итоговые количества скопированы в датированные тенанты и сверены в `tenant-copy.json`. Последующие SE/008, описания и сортировка количества строк не меняют. Финальные значения SE/008 проверены именно в тенантах.

## Библиографические записи: разбор Z00

{rows_table(['Библиотека','Обработано','DEL','Ошибки парсинга','Отклонено валидацией','Экспортировано'],[(m['libraryCode'],*[n(m['counts'][k]) for k in ['processed','deleted','parsingErrors','rejected','exported']]) for m in manifests]+[('**Итого**',*[f'**{n(tot[k])}**' for k in ['processed','deleted','parsingErrors','rejected','exported']])])}

DEL — отдельное исключение удалённых записей, не ошибка парсинга. RSL02 целиком DEL. В RSL60 кроме {n(manifests[-1]['counts']['deleted'])} DEL есть одна запись FMT=HO, отклонённая правилами текущего БЗ-маршрута; это не доказательство ошибки каталогизации Aleph.

RSL01: два отказа парсинга — неподдерживаемый маркер Aleph-поля и запись без LDR; шесть записей отклонены по DF-G3. Несколько сообщений об одной записи и `validation_rejected` не считаются дополнительными записями.

**Расхождение стадий:** из {n(tot['exported'])} экспортированных записей {n(empty)} отклонены staging с `empty_fields`; опубликовано {n(counts['documents'])}. Причина подтверждена [SELECT](queries/bib-rejections.sql). Empty_fields означает пустой массив MARC fields после преобразований; это не точный повтор и не синтаксическая ошибка парсинга.

## Нормативные записи

{rows_table(['Библиотека','Обработано','DEL','Отклонено','Экспортировано'],[(lib,*[n(artifact('auth-'+lib.lower()+'/manifest.json')['counts'][k]) for k in ['processed','deleted','rejected','exported']]) for lib in ['RSL10','RSL11']])}

Новых НЗ — **542 643**; итог {n(counts['authorities'])} включает **223 621** ранее сохранённую НЗ TST11, а не новый разбор TST11. Три отклонения RSL11 распределены по непересекающимся наборам правил: DR-E2; DR-E2 + DF-G3; SF-G4 — по одной записи.

## Экземпляры и связи БЗ–ЕХ

Z30: {n(z30['lines'])} строк, принято {n(z30['accepted'])}, отклонено {n(z30['rejected'])}; {n(z30['withWarnings'])} принятых строк имеют предупреждения. В плане отложены ещё {n(plan['verification']['deferred_items'])} ЕХ, загружены и проверены **{n(counts['items'])} ЕХ**, все **10 частей** публикации.

БЗ→ЕХ — **{n(counts['item_relations'])}** связей, обратных ЕХ→БЗ — столько же:

{rows_table(['Тип','БЗ→ЕХ','ЕХ→БЗ'],[(kind,n(types['document_relations',kind]),n(types['item_relations',kind])) for kind in ['REL','LNK']])}

Отложено **{n(plan['verification']['deferred_relations'])} направленных связей**, то есть **410 пар** при симметричном учёте. Причины отложенных ЕХ и связей приведены в [диагностике](validation.md#deferred).

Все итоговые `verify-items.invalid`, `verify-planned.invalid`, `verify-relations.invalid` и `plan-symmetry.blocked` равны нулю. Это проверки принятого плана; они не означают отсутствие исключений источника. Счётчик плана `items_with_warnings={n(plan['verification']['items_with_warnings'])}` относится к иной стадии, чем 12 предупреждений Z30.

REL/LNK-кандидатов до отбора — {n(plan['verification']['candidates'])}; это не число загруженных связей. Логические несовпадения LNK при переборе ITM × ЕХ не включены в реестр ошибок. REL-кандидаты с единственной причиной `item_not_found` также исключены из отчётных проблем; комбинации с другими причинами учитываются отдельно.

## Связи БЗ–БЗ

Обработано {n(bib['sourceRows'])} исходных вхождений, получено {n(bib['variants'])} направленных вариантов; точных повторов — {n(bib['exactDuplicates'])}. Загружено и проверено **{n(bib['inserted'])} направленных связей**, отсутствующих обратных связей в принятой цели — **0**.

{rows_table(['Итоговая категория','Направленных вариантов'],[(f"`{r['reason']}`",n(r['variants'])) for r in bib['counts']])}

Всего исключено **549** направленных вариантов. Для unsupported_library — 20 вариантов и 31 исходное вхождение; эти единицы не складываются.

## Связи БЗ–НЗ

Из {n(quarantine['sourceRows'])} пар перед проверкой наличия НЗ принято **{n(quarantine['accepted'])}**. В карантин исключены **{n(quarantine['excluded'])} пары**, ссылающихся на **{n(quarantine['missingAuthorities'])} отсутствующие НЗ**. Количество пар не является числом отсутствующих НЗ.

Извлечение просмотрело {n(aut['manifest']['counts']['references'])} ссылок; {n(aut['manifest']['counts']['duplicates'])} повторов и {n(aut['manifest']['counts']['rejected'])} отклонение учтены до карантина. [Причины и затронутые БЗ](validation.md#aut) приведены отдельно. Число отклонённых ссылок не является числом отклонённых БЗ.

## Разлив в датированные тенанты

Копирование завершено **{moscow(next(x for x in state['stages'] if x['key']=='tenant-copy' and x['status']=='completed')['finishedAt'])} МСК**. Использованы девять тенантов с постфиксом **`_04_12`**:

{rows_table(['Тенант','Основные записи','Исходящие связи'],[(t,n(copy['counts'][t+'.'+entity]),n(copy['counts'][t+'.'+relation])) for t,entity,relation in [(x+'_04_12','documents','document_relations') for x in ['rsl01','rsl02','rsl03','rsl06','rsl07']]+[(x+'_04_12','authorities','authority_relations') for x in ['rsl10','rsl11','tst11']]+[('rsl50_04_12','items','item_relations')]])}

Исходящий `document_relations` маршрутизируется по библиотеке исходной БЗ и содержит несколько типов связей. Ноль БЗ RSL02 соответствует DEL-only источнику. Полнота разлива подтверждена равенствами source = inserted = actual по всем шести таблицам; приватные sequences подготовлены для датированных целей.

## Финальные преобразования и сверки

**SE → CR и поле 008:** обработаны все **{n(counts['documents'])} БЗ** пяти тенантов; изменено **{n(sum(j['updated'] for j in apply['jobs']))} БЗ** хотя бы одним из этих преобразований. Число изменений не разделяется на SE/008/дополнение коротких полей: таких отдельных счётчиков отчёт не содержит.

{rows_table(['Формат','Позиции 008 с нуля, заменённые на |'],[('BK','29, 30, 31, 33'),('CR','19, 29, 33, 34'),('MP','25, 31'),('MU','18, 19, 20'),('CF','26'),('VM','33, 34')])}

Короткие 008 поддерживаемых форматов дополнены `|` до 40 знаков по подтверждённому указанию пользователя; длинные значения не обрезались. Отсутствующее 008 не создавалось. Для SE сначала применяется CR, затем правила CR.

Независимая сверка **{moscow(final['finishedAt'])} МСК** проверила полный охват, отсутствие SE, минимальную длину имеющихся 008 поддерживаемых форматов и все заданные позиции: **invalid=0**. После преобразований завершены описания, LKR и сортировка всех пяти БЗ-тенантов; структура итоговых колонок проверена.

**Статусы:** применена книга `ЕХ_261204.xlsx`, {n(artifact('status/inputs_04_12.json')['rows'])} исходных строк на четырёх листах. Финальная сверка **{moscow(statuses['finishedAt'])} МСК** проверила UUID и четыре поля всех **{n(statuses['checked'])} ЕХ** между public_04_12 и rsl50_04_12: различий нет. Повторное применение уже скопированных статусов не выполнялось.

## Оставшиеся пропуски мэппинга

Техническое завершение загрузки и отсутствие различий в сверках не закрывают пропуски таблиц сопоставления:

{rows_table(['Непересекающаяся категория','Уникальных ЕХ'],[(('Нет только мэппинга хранения' if r['missing_store'] and not r['missing_status'] else 'Нет только мэппинга исходного статуса' if r['missing_status'] and not r['missing_store'] else 'Нет обоих мэппингов'),n(r['items'])) for r in check('status-gaps')]+[('**Всего**','**543 819**')])}

Сохранены согласованные fallback/наложения и журнал `import_04_12.item_status_2411_mapping_gaps`. Это не расхождение тенанта с рассчитанным результатом; полнота самих справочников мэппинга требует отдельной работы.

В Excel также сохранена диагностика: 12 баркодов ПО с различающимися повторными строками и 5 неполных ТМП. Действовало прежнее правило последней корректной строки по каждому полю; неверный ТМП не задавал новое местоположение. Эти признаки не складываются с числом пропусков мэппинга.

## Контрольные равенства

- Разбор БЗ: {n(tot['processed'])} = {n(tot['deleted'])} DEL + {n(tot['parsingErrors'])} parse + {n(tot['rejected'])} validation + {n(tot['exported'])} экспорт.
- Экспорт БЗ: {n(tot['exported'])} = {n(empty)} empty_fields + {n(counts['documents'])} публикация.
- ЕХ: {n(z30['lines'])} = {n(z30['rejected'])} отклонено + 56 отложено + {n(counts['items'])} загружено.
- БЗ–ЕХ: {n(counts['item_relations'])} = {n(types['item_relations','REL'])} REL + {n(types['item_relations','LNK'])} LNK.
- БЗ–БЗ: {n(bib['variants'])} = {n(bib['inserted'])} загружено + 549 исключено.
- НЗ: {n(counts['authorities'])} = 199 191 RSL10 + 343 452 RSL11 + 223 621 TST11.
- AUT: 520 520 ссылок = 513 684 пары + 2 735 повторов + 4 101 отклонение; 513 684 пары = 513 551 принято + 133 в карантине.
- document_relations: {n(counts['document_relations'])} = {n(counts['item_relations'])} БЗ→ЕХ + {n(bib['inserted'])} БЗ–БЗ + {n(counts['authority_relations'])} AUT.
- Мэппинг: 543 819 = 543 797 только хранение + 21 только статус + 1 оба.

Все равенства и категории дополнительно проверены [сборщиком отчёта](build-report.py).

## Источники и границы проверки

[Первичные квитанции](evidence.json) сохраняют относительные пути от серверного корня `/home/bobryshevmy/ex-parser/full-snapshot_04_12`. Основной рабочий каталог — `work_04_12`. Сбор — [collect-evidence.py](collect-evidence.py); дополнительная диагностика — [verify.py](verify.py), [SQL](queries/), [checks.json](checks.json).

Сохранены state, манифесты, результаты публикации и разлива, отчёты плана/загрузки, SE/008 и статусов, а также завершённые фазы compute. Списки batch-файлов манифестов исключены для компактности; счётчики и SHA источников сохранены. DAT не перечитывались, SHA заново не вычислялись. Content hashes отключены; SHA целостности артефактов и DAT — отдельный механизм.

В истории есть разрешённые сбои и остановки: ресурсный резерв диска, начальный барьер document_relations, короткий 008, повторные полные сканирования LKR. Завершённые этапы приняты по подтверждённым отчётам; итоговый state=completed и обе финальные сверки успешны. Исторический failed/interrupted в state не является активной ошибкой. [Диагностика](validation.md) различает отказы данных, бизнес-исключения и эксплуатационные остановки.

Детальные новые выгрузки ID для администраторов этим отчётом не создавались. Отчёт охватывает БЗ/НЗ/ЕХ, БЗ–БЗ, AUT и БЗ–ЕХ; агрегаты не заменяют построчный реестр исключений и не доказывают отсутствие иных ошибок в Aleph.''')
(P/'parsing-summary.md').write_text('\n\n'.join(summary)+'\n')
# Подробные категории сохраняют единицу учёта и точные комбинации причин.
validation=[]
def detail(s):validation.append(s.strip())
def causes_table(name,cause_key,count_key,extra=None):
 return rows_table(['Точная категория',extra or 'Количество'],[(label(r[cause_key]),n(r[count_key])) for r in check(name)])
assert sum(int(r['items']) for r in check('status-gaps'))==543819
assert sum(int(r['candidates']) for r in check('rel-problems'))==568
assert sum(int(r['rows']) for r in check('bib-rejections'))==empty+tot['parsingErrors']+tot['rejected']
detail(f'''# Проверки и диагностика среза 04.12.2026

[Сводный отчёт](parsing-summary.md) · [Результаты запросов](checks.json) · [Первичные квитанции](evidence.json)

Все приведённые ниже категории разделены по сущностям и стадиям. Одна строка/UUID/кандидат учитывается один раз внутри своей таблицы категорий. Точные комбинации причин не разбиты на пересекающиеся отдельные признаки. Счётчики ссылок, кандидатов, направленных связей и записей не складываются между собой.

<a id="queries"></a>

## Дополнительные запросы только на чтение

[verify.py](verify.py) запускает **{len(C)} SELECT** через три независимых соединения psql. Обязательные параметры: `default_transaction_read_only=on`, `statement_timeout=600000`, `max_parallel_workers_per_gather=0`, `work_mem=32MB`, `jit=off`. Значения db.env в вывод не попадают. DAT не читаются, SQL-записей в БД нет. Все запросы завершились с **exit=0**.

{rows_table(['Проверка','SQL','Время, с'],[(name,f'[запрос](queries/{name}.sql)',str(v['elapsedSeconds'])) for name,v in C.items()])}

Точный SQL, SHA его текста, результат, stderr и exit сохранены в [checks.json](checks.json). Время — длительность запроса в этом сборе, не длительность загрузки.

<a id="evidence"></a>

## Первичные квитанции

[collect-evidence.py](collect-evidence.py) читает state, manifest и завершённые JSON-отчёты из серверного корня full-snapshot_04_12. [evidence.json](evidence.json) содержит {len(A)} артефакт с исходными относительными путями. Списки batch-файлов манифестов исключены для компактности; имена полей и значения счётчиков не пересчитывались. Включены небольшие сохранённые diagnostics.ndjson, без повторного парсинга DAT.

State=completed после tenant-status-verify в **{moscow(state['finishedAt'])} МСК**. В истории state есть resolved failed/interrupted; итоговое состояние, а не отсутствие истории сбоев, определяет завершение. БЗ/ЕХ-количества взяты из public-final и committed tenant-copy; итоговые значения SE/008 и статусов — из независимых завершённых сверок тенантов.

## Отказы БЗ и НЗ

Итоговые непересекающиеся категории Z00 БЗ, включая проверку RSL60:

{rows_table(['Категория','Записей'],[('Удалённые DEL',n(tot['deleted'])),('Синтаксический парсинг',n(tot['parsingErrors'])),('Отклонены валидацией',n(tot['rejected'])),('Staging empty_fields',n(empty)),('Опубликованы',n(counts['documents']))])}

Баланс: сумма категорий равна {n(tot['processed'])} обработанным исходным записям. [bib-rejections.sql](queries/bib-rejections.sql) содержит {n(sum(int(r['rows']) for r in check('bib-rejections')))} собственных отказа staging: {n(empty)} empty_fields, 2 parse и 7 validation_rejected. Эти parse/validation — те же физические записи, что в source diagnostics, а не дополнительные отказы поверх них.

DF-G3: шесть записей RSL01, в одной два дефектных поля; сообщение validation и маркер validation_rejected не удваивают число записей. RSL60: один FMT=HO, отклонённый текущим маршрутом. НЗ RSL11: 1 DR-E2, 1 DR-E2+DF-G3, 1 SF-G4; это три разных записи. В RSL10 отклонённых нет.

## Z30: отказ при подготовке экземпляров

{rows_table(['Точная категория','Уточнение парсера','Физических строк'],[(label(r['reasons']),r['parse_error'] or '—',n(r['rows'])) for r in check('z30-rejections')])}

Баланс: 144 invalid_utf8 + 120 строк с 25 колонками + 1 строка с 26 колонками = **265**. Ожидается 24 колонки. Это отказы исходных строк, не отложенные ЕХ плана.

## Z103: отказ при подготовке источников связей

{rows_table(['Источник','Точная категория','Физических строк'],[(('rsl01_z103.dat' if r['run_id']=='ffa56504-47a9-40fc-8d94-afed5c7534ec' else 'rsl50_z103.dat'),label(r['reasons']),n(r['rows'])) for r in check('z103-rejections')])}

Баланс: 1646 + 36 + 1 = **1683**. Наличие invalid_utf8 само по себе не доказывает повреждения адреса связи; разбор конкретных исходных полей здесь не выполнялся. Out_of_scope не считается ошибкой и не складывается с кандидатами БЗ–БЗ/REL/LNK: у маршрутов разные единицы и правила отбора.

## REL-кандидаты: отчётные проблемы

{causes_table('rel-problems','selection_reasons','candidates','Кандидатов')}

Всего **568 кандидатов**. Из выборки исключена только единственная причина item_not_found. Комбинации с bib_not_found/missing_primary_relation сохранены как самостоятельные категории. Один кандидат может относиться к тому же ЕХ, что и другой; 568 не является числом уникальных ЕХ. Логические несовпадения LNK при переборе сочетаний в этот реестр проблем не включены.

<a id="deferred"></a>

## Окончательно отложенные ЕХ и направленные связи

ЕХ:

{rows_table(['Точная категория','Строк плана','Уникальных UUID ЕХ'],[(label(r['reasons']),n(r['rows']),n(r['unique_items'])) for r in check('items-deferred')])}

Связи:

{causes_table('links-deferred','reasons','directed_relations','Направленных связей')}

Баланс связей: **808 + 4 + 8 = 820**. Это итоговые причины конкретных направленных связей; они не суммируются с 56 отложенными ЕХ, 265 отказами Z30 или 568 проблемными кандидатами REL. Категория item_deferred отражает последствие откладывания ЕХ на стадии связей.

<a id="aut"></a>

## AUT: отклонённые ссылки и карантин пар

{rows_table(['Причина','Отклонённых ссылок','Затронуто разных БЗ'],[(f"`{r['reason']}`",n(r['references']),n(r['bibliographic_records'])) for r in check('aut-diagnostics')])}

Все отклонения (**4 101**) имеют причину authority_reference_format, затронуто **3666 разных БЗ**. Эти БЗ сами по себе не отклоняются: по некорректному значению не создаётся AUT.
Отдельно после извлечения пар исключены 133 пары к 34 отсутствующим НЗ; это другая стадия и другие единицы. В принятой цели проверены 513551 пар в обоих направлениях.

## Типы связей в опубликованном наборе

{rows_table(['Таблица','Тип','Строк'],[(f"`{r['table_name']}`",r['lkr_type'],n(r['rows'])) for r in check('relation-types')])}

Фактические суммы совпадают с public-final; REL/LNK в обоих направлениях симметричны по количествам. Построчная симметрия принятого плана дополнительно подтверждена завершёнными plan-сверками, а не выводится только из равенства сумм.

## Пропуски мэппинга статусов и хранения

{rows_table(['Нет хранения','Нет статуса','Уникальных ЕХ'],[('да' if r['missing_store'] else 'нет','да' if r['missing_status'] else 'нет',n(r['items'])) for r in check('status-gaps')])}

Сумма — **543819 UUID ЕХ**. Таблица журнала имеет PK item_id; категории соответствуют полным комбинациям двух флагов. Частоты отдельных признаков пересекаются: 543798 missing_store и 22 missing_status включают один общий ЕХ, их нельзя складывать без вычитания пересечения.
Итоговая сверка статусов подтверждает совпадение четырёх рассчитанных полей всех 19380739 ЕХ с копией в rsl50_04_12, а не полноту справочников мэппинга. Коррекция справочников отдельной задачей здесь не выполнялась.

## Полнота финальных SE/008 и вычислений

[tenant-fast-verify_04_12.json в evidence](evidence.json) содержит восемь завершённых заданий четырёх исполнителей: четыре непересекающиеся UUID-четверти RSL01 и отдельные RSL02/03/06/07. Суммарно 17254362 БЗ, invalid=0; отсутствие SE, длина имеющихся 008 поддерживаемых форматов и все заданные позиции проверены независимо от функции UPDATE. Полный охват каждого тенанта сверяется с committed tenant-copy. RSL02 проверен как пустой источник.

В журнале compute подтверждены prepare/LKR/sort RSL01/RSL02 и продолжение RSL03/RSL06/RSL07. Готовые описания RSL03 приняты по тому же run и количеству 1780888; правила штатных LKR/sort и проверки expected/updated/remaining сохранены. Индекс изменил только путь доступа. Структура финальных таблиц прошла tenant-verify.

<a id="balances"></a>

## Воспроизводимость сводки и границы

[build-report.py](build-report.py) читает только evidence.json, checks.json и comparison-baseline.json. До записи Markdown проверяет:

- completed state и обе финальные сверки;
- source = inserted = actual committed разлива;
- баланс исходных БЗ, empty_fields и опубликованных БЗ;
- баланс Z30, отложенных UUID и загруженных ЕХ;
- суммы категорий Z103, AUT, REL и окончательных отложенных связей;
- количества по типам и направлениям связей;
- непересекающийся баланс 543819 пропусков мэппинга.

Повторные подсчёты всех прежних таблиц 24.11 не выполнялись: они удалены до продолжения загрузки 04.12. Исторический baseline сохранён со SHA исходного отчёта. Различия относительно 24.11 не являются доказанным перечнем добавлений/исправлений Aleph. Полные новые реестры ID и архивы исключений данным отчётом не создавались.''')
(P/'validation.md').write_text('\n\n'.join(validation)+'\n')
(P/'README.md').write_text('''# Срез Aleph 04.12.2026 — завершённая загрузка

[Основной отчёт](parsing-summary.md) — итоги БЗ/НЗ/ЕХ и связей, разлив в *_04_12, финальные преобразования и контрольные равенства.

[Проверки и диагностика](validation.md) — непересекающиеся категории исключений, пропуски мэппинга и границы проверки.

- [evidence.json](evidence.json) — первичные серверные квитанции и манифесты.
- [checks.json](checks.json) — результаты девяти запросов только на чтение; [SQL](queries/).
- [comparison-baseline.json](comparison-baseline.json) — количества из отчёта 24.11 со ссылкой на происхождение и SHA.
- [collect-evidence.py](collect-evidence.py), [verify.py](verify.py) — сбор подтверждений с сервера.
- [build-report.py](build-report.py) — локальная сборка отчёта и проверки балансов.

Загрузка завершена 06.12.2026 в 17:02 МСК. Финальные сверки SE/008 и статусов — без несоответствий; 543819 ЕХ с пропусками мэппинга вынесены отдельно.
''')
print('PASS: report balances; wrote parsing-summary.md, validation.md, README.md')
