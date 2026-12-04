using System.Text.Json.Nodes;

namespace CrDigital.Api;
public sealed partial class Rotinas {
    public async Task<JsonObject> Resumo(string idTexto) {
        var id=Contract.Id(idTexto,"ID de reunião inválido");
        var arg=Long("id",id);
        var reuniao=await db.Read("""
            SELECT to_jsonb(r) FROM (
              SELECT r.id,coalesce(r.planta_id,0) planta_id,CASE WHEN p.id IS NOT NULL THEN jsonb_build_object('nome',p.nome,'codigo',p.codigo) END planta,
              r.nivel,coalesce(to_char(r.data_reuniao,'YYYY-MM-DD'),'') data_reuniao,coalesce(r.dia_semana,'') dia_semana,
              coalesce(to_char(r.inicio,'YYYY-MM-DD HH24:MI:SS'),'') inicio,coalesce(to_char(r.fim,'YYYY-MM-DD HH24:MI:SS'),'') fim,
              coalesce(r.status,'') status,coalesce(r.campo_timer_segundos,0) campo_timer_segundos,coalesce(r.resumo_texto,'') resumo_texto
              FROM reuniao r LEFT JOIN planta p ON p.id=r.planta_id WHERE r.id=@id
            ) r
            """,arg);
        if(reuniao is null) throw new ContractException(404,new {erro="Reunião não encontrada"});
        var participantes=Array(await db.Read("""
            SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY pessoa_id),'[]') FROM (
              SELECT u.pessoa_id,coalesce(p.nome,'Desconhecido') nome,p.email,p.cargo,coalesce(u.presente,false) presente,coalesce(u.papel,'PARTICIPANTE') papel
              FROM reuniao_usuario u LEFT JOIN pessoa p ON p.id=u.pessoa_id WHERE u.reuniao_id=@id
            ) x
            """,arg));
        var pilares=Array(await db.Read("""
            SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY pilar_id),'[]') FROM (
              SELECT rp.pilar_id,coalesce(p.descricao,'Pilar') descricao,coalesce(p.ordem,0) ordem,coalesce(rp.timer_segundos,0) timer_segundos,
              coalesce(rp.observacao,'') observacao FROM reuniao_pilar rp LEFT JOIN pilar p ON p.id=rp.pilar_id WHERE rp.reuniao_id=@id
            ) x
            """,arg));
        var medicoes=Array(await db.Read("""
            SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY id),'[]') FROM (
              SELECT v.id,coalesce(v.indicador_id,0) indicador_id,to_char(v.periodo,'YYYY-MM-DD') periodo,v.real,v.acumulado,v.override_valor,v.origem,
              i.id def_id,i.nome,i.unidade,i.limite_verde,i.limite_amarelo
              FROM indicador_valor v LEFT JOIN indicador i ON i.id=v.indicador_id WHERE v.reuniao_id=@id
            ) x
            """,arg));
        var indicadores=new JsonArray(medicoes.Select(m=>(JsonNode?)Kpi(m!,true)).ToArray());
        var planos=Array(await db.Read("""
            WITH selected AS MATERIALIZED (SELECT * FROM plano_acao WHERE reuniao_id=@id), com AS (
              SELECT entidade_id,jsonb_agg(jsonb_build_object('texto',texto,'criado_em',coalesce(to_char(criado_em,'YYYY-MM-DD HH24:MI:SS'),'')) ORDER BY id) items
              FROM comentario WHERE entidade_tipo='PLANO' AND entidade_id IN(SELECT id FROM selected) GROUP BY entidade_id
            ), items AS (
              SELECT s.id,CASE WHEN p.id IS NOT NULL THEN jsonb_build_object('id',p.id,'nome',p.nome,'cargo',p.cargo) END dono,
              coalesce(s.descricao,'') descricao,coalesce(to_char(s.prazo,'YYYY-MM-DD'),'') prazo,coalesce(s.status,'') status,
              coalesce(s.semaforo,'') semaforo,coalesce(s.concluido,false) concluido,coalesce(com.items,'[]') comentarios
              FROM selected s LEFT JOIN pessoa p ON p.id=s.dono_id LEFT JOIN com ON com.entidade_id=s.id
            ) SELECT coalesce(jsonb_agg(to_jsonb(items) ORDER BY id),'[]') FROM items
            """,arg));
        var piaps=Array(await db.Read("""
            WITH selected AS MATERIALIZED (SELECT * FROM piap WHERE reuniao_id=@id), esc AS (
              SELECT piap_id,jsonb_agg(jsonb_build_object('id',id,'nivel_origem',coalesce(nivel_origem,''),'nivel_destino',coalesce(nivel_destino,''),
              'campo_escalonado_id',campo_escalonado_id,'motivo',coalesce(motivo,'')) ORDER BY id) items
              FROM escalonamento WHERE piap_id IN(SELECT id FROM selected) GROUP BY piap_id
            ), items AS (
              SELECT s.id,coalesce(s.criado_por,0) criado_por_id,s.problema,s.impacto,s.acao_imediata,coalesce(s.top3,false) top3,
              coalesce(s.go_and_see,false) go_and_see,coalesce(s.suporte_solicitado,false) suporte_solicitado,s.status,
              coalesce(to_char(s.criado_em,'YYYY-MM-DD HH24:MI:SS'),'') criado_em,coalesce(esc.items,'[]') escalonamentos
              FROM selected s LEFT JOIN esc ON esc.piap_id=s.id
            ) SELECT coalesce(jsonb_agg(to_jsonb(items) ORDER BY id),'[]') FROM items
            """,arg));
        var comentarios=Array(await db.Read("""
            SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY id),'[]') FROM (
              SELECT c.id,coalesce(p.nome,'N/A') autor,c.texto,coalesce(to_char(c.criado_em,'YYYY-MM-DD HH24:MI:SS'),'') criado_em
              FROM comentario c LEFT JOIN pessoa p ON p.id=c.pessoa_id WHERE entidade_tipo='REUNIAO' AND entidade_id=@id
            ) x
            """,arg));
        return Metadata(new JsonObject {
          ["reuniao"]=reuniao,["tempo_total_pilares_segundos"]=pilares.Sum(p=>p!["timer_segundos"]!.GetValue<int>()),
          ["participantes"]=participantes,["pilares"]=pilares,["indicadores"]=indicadores,["planos_acao"]=planos,["piaps"]=piaps,["comentarios"]=comentarios
        });
    }
}
