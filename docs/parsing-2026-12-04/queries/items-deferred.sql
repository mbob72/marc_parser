-- Только чтение; срез 04.12.2026. Комбинации причин не разделяются.
SELECT reasons,count(*)::text rows,count(DISTINCT item_id)::text unique_items FROM import_04_12.bib_item_plan_items WHERE candidate_run_id='2a0a72eb-c272-40da-8b14-9ba3490a0f4c' AND cardinality(reasons)>0 GROUP BY reasons ORDER BY reasons;
