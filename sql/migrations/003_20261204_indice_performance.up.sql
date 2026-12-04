-- Issue #3: índices estritamente associados a Seq Scan nos planos AS-IS.
-- Aplicar em janela de manutenção; CREATE INDEX transacional bloqueia escritas concorrentes.
BEGIN;
CREATE INDEX idx_indicador_valor_reuniao ON public.indicador_valor (reuniao_id);
CREATE INDEX idx_indicador_valor_planta_periodo ON public.indicador_valor (planta_id, periodo);
CREATE INDEX idx_meta_indicador_planta_indicador_periodo ON public.meta_indicador (planta_id, indicador_id, periodo);
CREATE INDEX idx_plano_acao_reuniao ON public.plano_acao (reuniao_id);
CREATE INDEX idx_piap_reuniao ON public.piap (reuniao_id);
CREATE INDEX idx_dashboard_snapshot_planta_periodo_id ON public.dashboard_snapshot (planta_id, periodo DESC, id DESC);
CREATE INDEX idx_escalonamento_piap_id ON public.escalonamento (piap_id, id);
CREATE INDEX idx_comentario_entidade_criado_em ON public.comentario (entidade_tipo, entidade_id, criado_em DESC);
COMMIT;
