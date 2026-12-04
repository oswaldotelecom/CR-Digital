using System.Text.Json.Nodes;
using NpgsqlTypes;

namespace CrDigital.Api;
public sealed partial class Rotinas(Database db) {
    private static (string,object?,NpgsqlDbType) Text(string n,string? v)=>(n,v,NpgsqlDbType.Text);
    private static (string,object?,NpgsqlDbType) Long(string n,long? v)=>(n,v,NpgsqlDbType.Bigint);
    private static (string,object?,NpgsqlDbType) Int(string n,int v)=>(n,v,NpgsqlDbType.Integer);
    private static (string,object?,NpgsqlDbType) Bool(string n,bool? v)=>(n,v,NpgsqlDbType.Boolean);
    private static JsonArray Array(JsonNode? n)=>n as JsonArray??new JsonArray();
    private JsonObject List(JsonArray items)=>new() {
        ["total"]=items.Count,["tempo_ms"]=db.Milliseconds,["consultas_sql"]=db.Count,["itens"]=items
    };
    private JsonObject Metadata(JsonObject o) {
        o["tempo_ms"]=db.Milliseconds; o["consultas_sql"]=db.Count; return o;
    }
    public async Task<JsonObject> Reunioes(string? plantaId,string? nivel,string? turno) {
        long? pid=null;
        if(!string.IsNullOrWhiteSpace(plantaId)) {
            try {pid=Contract.Id(plantaId,"plantaId inválido");}
            catch(ContractException) {throw new ContractException(400,new {erro="plantaId inválido",valor_recebido=plantaId});}
        }
        return List(Array(await db.Read("""
            WITH selected AS MATERIALIZED (
              SELECT * FROM reuniao WHERE (@planta IS NULL OR planta_id=@planta)
              AND (@nivel IS NULL OR nivel=@nivel)
              AND (@turno IS NULL OR CASE @turno WHEN 'A' THEN extract(hour from inicio)>=6 AND extract(hour from inicio)<14
                WHEN 'B' THEN extract(hour from inicio)>=14 AND extract(hour from inicio)<22
                WHEN 'C' THEN extract(hour from inicio)>=22 OR extract(hour from inicio)<6 END)
              ORDER BY id LIMIT 12
            ), pres AS (
              SELECT reuniao_id,count(*) total,count(*) FILTER(WHERE presente) presentes FROM reuniao_usuario
              WHERE reuniao_id IN (SELECT id FROM selected) GROUP BY reuniao_id
            ), ps AS (
              SELECT reuniao_id,count(*) total FROM piap WHERE reuniao_id IN (SELECT id FROM selected) GROUP BY reuniao_id
            ), ac AS (
              SELECT reuniao_id,count(*) total FROM plano_acao WHERE reuniao_id IN (SELECT id FROM selected)
                AND NOT coalesce(concluido,false) AND upper(coalesce(status,'')) NOT IN ('CONCLUIDO','CANCELADO') GROUP BY reuniao_id
            ), items AS (
              SELECT r.id,coalesce(r.planta_id,0) planta_id,coalesce(p.nome||' ('||p.codigo||')','Unidade #'||coalesce(r.planta_id,0)) planta_nome,
              r.nivel,coalesce(to_char(r.data_reuniao,'YYYY-MM-DD'),'') data_reuniao,coalesce(r.dia_semana,'') dia_semana,
              coalesce(to_char(r.inicio,'YYYY-MM-DD HH24:MI:SS'),'') inicio,coalesce(to_char(r.fim,'YYYY-MM-DD HH24:MI:SS'),'') fim,
              coalesce(r.status,'ABERTA') status,coalesce(r.campo_timer_segundos,0) campo_timer_segundos,coalesce(r.resumo_texto,'') resumo_texto,
              coalesce(pres.total,0) total_participantes,coalesce(pres.presentes,0) total_presentes,
              coalesce(ps.total,0) total_piaps,coalesce(ac.total,0) total_planos_abertos
              FROM selected r LEFT JOIN planta p ON p.id=r.planta_id LEFT JOIN pres ON pres.reuniao_id=r.id
              LEFT JOIN ps ON ps.reuniao_id=r.id LEFT JOIN ac ON ac.reuniao_id=r.id
            ) SELECT coalesce(jsonb_agg(to_jsonb(items) ORDER BY id),'[]') FROM items
            """,Long("planta",pid),Text("nivel",Contract.Nivel(nivel,"nivel")),Text("turno",Contract.Turno(turno)))));
    }
    public async Task<JsonObject> Piaps(string? status,string? top3)=>List(Array(await db.Read("""
        WITH selected AS MATERIALIZED (
          SELECT * FROM piap WHERE (@status IS NULL OR upper(status)=@status) AND (@top3 IS NULL OR top3=@top3) ORDER BY id LIMIT 12
        ), esc AS (
          SELECT piap_id,jsonb_agg(jsonb_build_object('id',id,'nivel_origem',coalesce(nivel_origem,'N1'),
              'nivel_destino',coalesce(nivel_destino,'N2'),'campo_escalonado_id',campo_escalonado_id,'motivo',coalesce(motivo,''),
              'criado_em',coalesce(to_char(criado_em,'YYYY-MM-DD HH24:MI:SS'),'')) ORDER BY id) items
          FROM escalonamento WHERE piap_id IN(SELECT id FROM selected) GROUP BY piap_id
        ), ranked AS (
          SELECT c.*,row_number() OVER(PARTITION BY entidade_id ORDER BY criado_em DESC,id) rn FROM comentario c
          WHERE entidade_tipo='PIAP' AND entidade_id IN(SELECT id FROM selected)
        ), com AS (
          SELECT entidade_id,jsonb_agg(jsonb_build_object('id',c.id,'autor',coalesce(p.nome,'N/A'),'texto',c.texto,
              'criado_em',coalesce(to_char(c.criado_em,'YYYY-MM-DD HH24:MI:SS'),'')) ORDER BY c.rn) items
          FROM ranked c LEFT JOIN pessoa p ON p.id=c.pessoa_id WHERE rn<=5 GROUP BY entidade_id
        ), items AS (
          SELECT s.id,coalesce(s.planta_id,0) planta_id,coalesce(s.reuniao_id,0) reuniao_id,
            CASE WHEN p.id IS NOT NULL THEN jsonb_build_object('id',p.id,'nome',p.nome,'cargo',p.cargo) END criado_por,
            coalesce(s.problema,'') problema,coalesce(s.impacto,'') impacto,coalesce(s.acao_imediata,'') acao_imediata,
            coalesce(s.top3,false) top3,coalesce(s.go_and_see,false) go_and_see,coalesce(s.suporte_solicitado,false) suporte_solicitado,
            coalesce(s.status,'') status,coalesce(to_char(s.criado_em,'YYYY-MM-DD HH24:MI:SS'),'') criado_em,
            coalesce(esc.items,'[]') escalonamentos,coalesce(com.items,'[]') comentarios 
          FROM selected s LEFT JOIN pessoa p ON p.id=s.criado_por LEFT JOIN esc ON esc.piap_id=s.id LEFT JOIN com ON com.entidade_id=s.id
        ) SELECT coalesce(jsonb_agg(to_jsonb(items) ORDER BY id),'[]') FROM items
        """,Text("status",Contract.Status(status)),Bool("top3",Contract.Top3(top3)))));
    public async Task<JsonObject> Escalonamentos(string? origem,string? destino)=>List(Array(await db.Read("""
        WITH selected AS MATERIALIZED (
          SELECT * FROM escalonamento WHERE (@origem IS NULL OR nivel_origem=@origem) AND (@destino IS NULL OR nivel_destino=@destino)
          ORDER BY id LIMIT 15
        ), items AS (
          SELECT e.id,coalesce(e.piap_id,0) piap_id,coalesce(e.nivel_origem,'') nivel_origem,coalesce(e.nivel_destino,'') nivel_destino,
            e.campo_escalonado_id,CASE WHEN a.id IS NOT NULL THEN jsonb_build_object('id',a.id,'nivel_origem',a.nivel_origem,'nivel_destino',a.nivel_destino) END escalonamento_anterior,
            coalesce(e.motivo,'') motivo,coalesce(to_char(e.criado_em,'YYYY-MM-DD HH24:MI:SS'),'') criado_em,
            CASE WHEN p.id IS NOT NULL THEN jsonb_build_object('problema',p.problema,'status',p.status,'planta_id',coalesce(p.planta_id,0)) END piap_resumo
          FROM selected e LEFT JOIN escalonamento a ON a.id=e.campo_escalonado_id AND e.campo_escalonado_id>0 LEFT JOIN piap p ON p.id=e.piap_id
        ) SELECT coalesce(jsonb_agg(to_jsonb(items) ORDER BY id),'[]') FROM items
        """,Text("origem",Contract.Nivel(origem,"nivelOrigem")),Text("destino",Contract.Nivel(destino,"nivelDestino")))));
}
