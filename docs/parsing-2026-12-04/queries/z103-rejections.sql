-- Только чтение; срез 04.12.2026. Комбинации причин не разделяются.
SELECT run_id,reasons,count(*)::text rows FROM import_04_12.relation_records WHERE run_id IN ('ffa56504-47a9-40fc-8d94-afed5c7534ec','33abed76-4cf5-452c-9b58-ee2f9e99125b') AND final AND disposition='rejected' GROUP BY 1,2 ORDER BY 1,2;
