-- Только чтение. Единица: точные комбинации собственных причин
SELECT reasons,count(*)::text rows FROM import_04_12.item_record_checks WHERE candidate_run_id='2a0a72eb-c272-40da-8b14-9ba3490a0f4c' GROUP BY reasons;
