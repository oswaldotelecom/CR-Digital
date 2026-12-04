-- Ordenação determinística do JSON de cada linha, independente da ordem física/índice.
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT format('SELECT %L AS tabela, count(*) AS registros, md5(string_agg(md5(to_jsonb(t)::text), '''' ORDER BY md5(to_jsonb(t)::text))) AS checksum FROM %I.%I AS t;',tablename,schemaname,tablename) FROM pg_tables WHERE schemaname='public' ORDER BY tablename \gexec
SELECT conrelid::regclass, conname, convalidated, pg_get_constraintdef(oid) FROM pg_constraint WHERE connamespace='public'::regnamespace ORDER BY 1,2;
SELECT table_name,column_name,ordinal_position,data_type,is_nullable,column_default FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name,ordinal_position;
ROLLBACK;
