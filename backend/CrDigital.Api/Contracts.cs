// Tipos de documentação OpenAPI correspondentes aos documentos JSON do legado.
// A camada de leitura projeta exatamente estes campos para evitar materializar entidades completas.
namespace CrDigital.Api;
public record HealthResponse(string status,string servico,string banco,string ultimaRequisicaoEm,long consultasAcumuladas);
public record ErrorResponse(string erro);
public record ListResponse<T>(int total,long tempo_ms,int consultas_sql,T[] itens);
public record ReuniaoItem(long id,int planta_id,string planta_nome,string nivel,string data_reuniao,string dia_semana,string inicio,string fim,string status,int campo_timer_segundos,string resumo_texto,int total_participantes,int total_presentes,int total_piaps,int total_planos_abertos);
public record Planta(int id,string nome,string codigo);
public record PlantaResumo(string nome,string codigo);
public record Pessoa(int id,string? nome,string? cargo);
public record DashboardResponse(Planta planta,long tempo_ms,int consultas_sql,Snapshot[] snapshots);
public record Snapshot(long id,int planta_id,string periodo,double delay,double speed_loss,double waste,double oee,string tendencia,bool recalculado,KpiDashboard[] kpis);
public record KpiDashboard(long medicao_id,int indicador_id,string nome,string unidade,double real,double acumulado,double? override_valor,double valor_efetivo,double meta,string tipo_periodo,string origem,string semaforo);
public record KpiResumo(long id,int indicador_id,string nome,string unidade,string periodo,double real,double acumulado,double? override_valor,double valor_efetivo,string origem,string semaforo);
public record EscalamentoBase(long id,string nivel_origem,string nivel_destino,long? campo_escalonado_id,string motivo);
public record EscalamentoPiap(long id,string nivel_origem,string nivel_destino,long? campo_escalonado_id,string motivo,string criado_em);
public record EscalamentoAnterior(long id,string? nivel_origem,string? nivel_destino);
public record PiapReferencia(string? problema,string? status,int planta_id);
public record EscalamentoItem(long id,long piap_id,string nivel_origem,string nivel_destino,long? campo_escalonado_id,EscalamentoAnterior? escalonamento_anterior,string motivo,string criado_em,PiapReferencia? piap_resumo);
public record Comentario(long id,string autor,string? texto,string criado_em);
public record ComentarioPlano(string? texto,string criado_em);
public record PiapItem(long id,int planta_id,long reuniao_id,Pessoa? criado_por,string problema,string impacto,string acao_imediata,bool top3,bool go_and_see,bool suporte_solicitado,string status,string criado_em,EscalamentoPiap[] escalonamentos,Comentario[] comentarios);
public record PiapResumo(long id,int criado_por_id,string? problema,string? impacto,string? acao_imediata,bool top3,bool go_and_see,bool suporte_solicitado,string? status,string criado_em,EscalamentoBase[] escalonamentos);
public record ReuniaoResumo(long id,int planta_id,PlantaResumo? planta,string nivel,string data_reuniao,string dia_semana,string inicio,string fim,string status,int campo_timer_segundos,string resumo_texto);
public record Participante(int pessoa_id,string nome,string? email,string? cargo,bool presente,string papel);
public record Pilar(int pilar_id,string descricao,int ordem,int timer_segundos,string observacao);
public record Plano(long id,Pessoa? dono,string descricao,string prazo,string status,string semaforo,bool concluido,ComentarioPlano[] comentarios);
public record ResumoResponse(long tempo_ms,int consultas_sql,ReuniaoResumo reuniao,int tempo_total_pilares_segundos,Participante[] participantes,Pilar[] pilares,KpiResumo[] indicadores,Plano[] planos_acao,PiapResumo[] piaps,Comentario[] comentarios);
