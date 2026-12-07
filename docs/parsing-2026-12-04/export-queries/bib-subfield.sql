-- Только чтение. Единица: БЗ
SELECT lower(library_code)||'_z00.dat' file,lpad(system_number::text,9,'0') key,'Z00_DOC_NUMBER' key_name,rejection_reasons reasons,source_record_index,byte_offset,byte_length FROM import_04_12.bib_records WHERE rejection_code='validation_rejected' AND library_code='RSL01';
