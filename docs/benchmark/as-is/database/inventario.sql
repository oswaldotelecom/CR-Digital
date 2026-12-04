\pset pager off
BEGIN READ ONLY;
SELECT version(), current_database(), now();
SELECT name, setting, unit, source FROM pg_settings WHERE name IN ('shared_buffers','effective_cache_size','work_mem','maintenance_work_mem','random_page_cost','seq_page_cost','max_parallel_workers_per_gather','max_connections','jit','track_io_timing','autovacuum','default_statistics_target','effective_io_concurrency','TimeZone','server_encoding','block_size') ORDER BY name;
SELECT schemaname, tablename, indexname, indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY tablename,indexname;
SELECT conrelid::regclass AS tabela, contype, conname, pg_get_constraintdef(oid) AS definicao FROM pg_constraint WHERE connamespace='public'::regnamespace ORDER BY 1,2,3;
SELECT format('SELECT %L AS tabela, count(*) AS registros FROM %I.%I;',tablename,schemaname,tablename) FROM pg_tables WHERE schemaname='public' ORDER BY tablename \gexec
SELECT relname,n_live_tup,n_dead_tup,last_analyze,last_autoanalyze,pg_total_relation_size(relid) AS bytes FROM pg_stat_user_tables ORDER BY relname;
SELECT count(*) AS outras_sessoes_ativas FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid() AND state='active';
ROLLBACK;
