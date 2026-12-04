-- Consultas do legado, parâmetros fixos e reproduzíveis (sem alterações).
-- GerenciadorCrDigital.cs:144-179
-- Q01 reunioes filtradas
SELECT id, planta_id, nivel, data_reuniao, dia_semana, inicio, fim, status, campo_timer_segundos, resumo_texto FROM reuniao WHERE planta_id=1 AND nivel='N1' ORDER BY id ASC LIMIT 12;
-- Q02 presenca (Gerenciador:258)
SELECT pessoa_id, presente, papel FROM reuniao_usuario WHERE reuniao_id=2;
-- Q03 pilares (Gerenciador:599)
SELECT pilar_id, timer_segundos, observacao FROM reuniao_pilar WHERE reuniao_id=2;
-- Q04 indicadores reuniao (Gerenciador:647)
SELECT id, indicador_id, periodo, real, acumulado, override_valor, origem, payload FROM indicador_valor WHERE reuniao_id=2;
-- Q05 planos (Gerenciador:767)
SELECT id, dono_id, descricao, prazo, status, semaforo, concluido FROM plano_acao WHERE reuniao_id=2;
-- Q06 piaps (Gerenciador:830)
SELECT id, criado_por, problema, impacto, acao_imediata, top3, go_and_see, suporte_solicitado, status, criado_em FROM piap WHERE reuniao_id=2;
-- Q07 snapshots (MotorIndicadores:168)
SELECT id, planta_id, periodo, delay, speed_loss, waste, oee, kpi_json, recalculado FROM dashboard_snapshot WHERE planta_id=1 ORDER BY periodo DESC, id DESC LIMIT 10;
-- Q08 medicoes (MotorIndicadores:246)
SELECT id, indicador_id, reuniao_id, real, acumulado, override_valor, origem, payload FROM indicador_valor WHERE planta_id=1 AND periodo='2026-12-31' LIMIT 8;
-- Q09 metas (MotorIndicadores:289)
SELECT valor, tipo_periodo FROM meta_indicador WHERE planta_id=1 AND indicador_id=1 AND periodo='2026-12-31' LIMIT 1;
-- Q10 escalonamento (Processador:262)
SELECT id, nivel_origem, nivel_destino, campo_escalonado_id, motivo, criado_em FROM escalonamento WHERE piap_id=1 ORDER BY id ASC;
-- Q11 comentarios (Processador:300)
SELECT id, pessoa_id, texto, criado_em FROM comentario WHERE entidade_tipo='PIAP' AND entidade_id=1 ORDER BY criado_em DESC LIMIT 5;
-- Q12 listagem piaps (Processador:192-222)
SELECT id, planta_id, reuniao_id, criado_por, problema, impacto, acao_imediata, top3, go_and_see, suporte_solicitado, status, criado_em FROM piap ORDER BY id ASC LIMIT 12;
-- Q13 listagem escalonamentos (Processador:408-439)
SELECT id, piap_id, nivel_origem, nivel_destino, campo_escalonado_id, motivo, criado_em FROM escalonamento ORDER BY id ASC LIMIT 15;
-- Q14 reuniao por PK (Gerenciador:472)
SELECT id, planta_id, nivel, data_reuniao, dia_semana, inicio, fim, status, campo_timer_segundos, resumo_texto FROM reuniao WHERE id=2;
