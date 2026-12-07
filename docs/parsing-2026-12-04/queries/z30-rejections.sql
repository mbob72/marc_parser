-- Только чтение; срез 04.12.2026. Комбинации причин не разделяются.
SELECT reasons,parse_error,count(*)::text rows FROM import_04_12.item_records WHERE run_id='93585f66-a92c-43b5-9e68-c9dc1a4501d8' AND final AND disposition='rejected' GROUP BY 1,2 ORDER BY 1,2;
