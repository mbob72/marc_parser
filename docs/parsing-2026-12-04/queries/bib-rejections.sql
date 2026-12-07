-- Только чтение; срез 04.12.2026. Комбинации причин не разделяются.
SELECT library_code,rejection_code,rejection_reasons,count(*)::text rows FROM import_04_12.bib_records WHERE NOT accepted GROUP BY 1,2,3 ORDER BY 1,2,3;
