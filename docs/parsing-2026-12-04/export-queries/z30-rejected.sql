-- Только чтение. Единица: физические строки Z30
SELECT 'rsl50_z30_full.dat' file,record_key key,'Z30_REC_KEY' key_name,reasons,parse_error,source_line,fragment,byte_offset,byte_length FROM import_04_12.item_records WHERE run_id='93585f66-a92c-43b5-9e68-c9dc1a4501d8' AND final AND disposition='rejected';
