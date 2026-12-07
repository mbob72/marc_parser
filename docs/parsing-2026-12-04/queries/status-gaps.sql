-- Только чтение; срез 04.12.2026. Комбинации причин не разделяются.
SELECT missing_store,missing_status,count(*)::text items FROM import_04_12.item_status_2411_mapping_gaps GROUP BY 1,2 ORDER BY 1,2;
