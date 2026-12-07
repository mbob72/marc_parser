-- Только чтение. Единица: уникальные ЕХ
SELECT 'rsl50_z30_full.dat' file,p.record_key key,'Z30_REC_KEY' key_name,g.missing_store,g.missing_status FROM import_04_12.item_status_2411_mapping_gaps g LEFT JOIN import_04_12.bib_item_plan_items p ON p.candidate_run_id='2a0a72eb-c272-40da-8b14-9ba3490a0f4c' AND p.item_id=g.item_id;
