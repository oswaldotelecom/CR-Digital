SELECT t.relname AS tabela, i.relname AS indice, x.indisvalid, x.indisready, pg_relation_size(i.oid) AS bytes, pg_get_indexdef(i.oid)
FROM pg_index x JOIN pg_class i ON i.oid=x.indexrelid JOIN pg_class t ON t.oid=x.indrelid JOIN pg_namespace n ON n.oid=t.relnamespace WHERE n.nspname='public' ORDER BY 1,2;
