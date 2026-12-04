\timing on
EXPLAIN (ANALYZE, BUFFERS) SELECT pessoa_id,presente,papel FROM reuniao_usuario WHERE reuniao_id=1;
EXPLAIN (ANALYZE, BUFFERS) SELECT id,top3,status FROM piap WHERE reuniao_id=1;
EXPLAIN (ANALYZE, BUFFERS) SELECT id,concluido,status,semaforo FROM plano_acao WHERE reuniao_id=1;
EXPLAIN (ANALYZE, BUFFERS) SELECT valor,tipo_periodo FROM meta_indicador WHERE planta_id=1 AND indicador_id=1 AND periodo='2026-12-31' LIMIT 1;
EXPLAIN (ANALYZE, BUFFERS) SELECT id,planta_id,periodo,delay,speed_loss,waste,oee,kpi_json,recalculado FROM dashboard_snapshot WHERE planta_id=1 ORDER BY periodo DESC,id DESC LIMIT 10;
