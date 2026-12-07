-- Только чтение; срез 04.12.2026. Комбинации причин не разделяются.
SELECT 'document_relations'::text table_name,lkr_type,count(*)::text rows FROM public_04_12.document_relations GROUP BY lkr_type UNION ALL SELECT 'item_relations',lkr_type,count(*)::text FROM public_04_12.item_relations GROUP BY lkr_type ORDER BY 1,2;
