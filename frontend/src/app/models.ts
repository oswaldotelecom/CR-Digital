export interface Envelope<T> { total: number; itens: T[]; tempo_ms?: number; consultas_sql?: number }
export interface Plant { id: number; nome: string; codigo: string }
export interface Kpi { medicao_id?: number; id?: number; indicador_id: number; nome: string; unidade: string; real: number; acumulado: number; meta?: number|string; override_valor?: string|null; valor_efetivo?: number; origem?: string; semaforo?: string; periodo?: string; tipo_periodo?: string }
export interface Snapshot { id: number; periodo: string; delay: number; speed_loss: number; waste: number; oee: number; tendencia: string; recalculado: boolean; kpis: Kpi[] }
export interface DashboardData { planta: Plant; snapshots: Snapshot[] }
export interface Meeting { id: number; planta_id: number; planta_nome?: string; planta?: Plant; nivel: string; data_reuniao: string; dia_semana: string; inicio: string|null; fim: string|null; status: string; campo_timer_segundos: number; resumo_texto: string; total_participantes?: number; total_presentes?: number; total_piaps?: number; total_planos_abertos?: number }
export interface Comment { id: number; autor: string; texto: string; criado_em: string }
export interface Person { id: number; nome: string; cargo: string }
export interface Escalation { id: number; piap_id?: number; nivel_origem: string; nivel_destino: string; campo_escalonado_id?: number|null; motivo: string; criado_em: string; escalonamento_anterior?: Escalation|null; piap_resumo?: { problema: string; status: string; planta_id: number } }
export interface Piap { id: number; planta_id?: number; reuniao_id?: number; criado_por?: Person|null; problema: string; impacto: string; acao_imediata: string; status: string; top3: boolean; go_and_see: boolean; suporte_solicitado: boolean; criado_em: string; comentarios?: Comment[]; escalonamentos?: Escalation[] }
export interface Summary { reuniao: Meeting; tempo_total_pilares_segundos: number; participantes: Record<string,unknown>[]; pilares: Record<string,unknown>[]; indicadores: Kpi[]; planos_acao: Record<string,unknown>[]; piaps: Record<string,unknown>[]; comentarios: Comment[] }
