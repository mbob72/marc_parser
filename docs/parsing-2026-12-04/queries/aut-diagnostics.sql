-- Только чтение; срез 04.12.2026. Комбинации причин не разделяются.
SELECT reason,count(*)::text references,count(DISTINCT bib_id)::text bibliographic_records FROM import_04_12.bib_auth_diagnostics WHERE run_id='0c9685fe-c911-4685-99e0-4098ed072c8d' GROUP BY reason ORDER BY reason;
