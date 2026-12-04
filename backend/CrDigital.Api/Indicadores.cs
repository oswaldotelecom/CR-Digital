using System.Text.Json.Nodes;

namespace CrDigital.Api;
public sealed partial class Rotinas {
    private static double Number(JsonNode? n)=>n?.GetValue<double>()??0;
    private static string? String(JsonNode? n)=>n?.GetValue<string>();
    private static JsonObject Kpi(JsonNode m,bool resumo) {
        var nome=String(m["nome"])??(resumo?"KPI":"Desconhecido");
        var real=Number(m["real"]); var ov=Contract.Numero(String(m["override_valor"])); var efetivo=ov??real;
        var color=m["def_id"] is null?"VERDE":Contract.Semaforo(nome,efetivo,Number(m["limite_verde"]),Number(m["limite_amarelo"]),resumo);
        var result=new JsonObject {
            [resumo?"id":"medicao_id"]=m["id"]?.DeepClone(),["indicador_id"]=m["indicador_id"]?.DeepClone(),
            ["nome"]=nome,["unidade"]=String(m["unidade"])??"%",["real"]=real,["acumulado"]=Number(m["acumulado"]),
            ["override_valor"]=ov,["valor_efetivo"]=efetivo,["origem"]=String(m["origem"])??"SISTEMA",["semaforo"]=color
        };
        if(resumo) result["periodo"]=String(m["periodo"])??"";
        else {
            result["meta"]=Contract.Numero(String(m["meta_periodo"]))??Number(m["meta"]);
            result["tipo_periodo"]=string.IsNullOrWhiteSpace(String(m["tipo_periodo"]))?"DIA":String(m["tipo_periodo"]);
        }
        return result;
    }
    public async Task<JsonObject> Dashboard(string plantaId,string? dias) {
        var id=Contract.Id(plantaId,"ID de planta inválido");
        var planta=await db.Read("SELECT to_jsonb(p) FROM (SELECT id,nome,codigo FROM planta WHERE id=@id) p",Long("id",id));
        if(planta is null) throw new ContractException(404,new {erro="Planta não encontrada"});
        // Uma leitura para todos os snapshots e uma para todas as medições/metas dos períodos selecionados.
        var snapshots=Array(await db.Read("""
            SELECT coalesce(jsonb_agg(to_jsonb(s) ORDER BY periodo DESC,id DESC),'[]') FROM (
              SELECT id,planta_id,to_char(periodo,'YYYY-MM-DD') periodo,coalesce(delay,0) delay,coalesce(speed_loss,0) speed_loss,
              coalesce(waste,0) waste,coalesce(oee,0) oee,coalesce(recalculado,false) recalculado,kpi_json
              FROM dashboard_snapshot WHERE planta_id=@id ORDER BY dashboard_snapshot.periodo DESC,id DESC LIMIT @lim
            ) s
            """,Long("id",id),Int("lim",Contract.Snapshots(dias))));
        var measures=Array(await db.Read("""
            WITH periods AS (
              SELECT DISTINCT periodo FROM (SELECT periodo FROM dashboard_snapshot WHERE planta_id=@id ORDER BY periodo DESC,id DESC LIMIT @lim) s
            ), ranked AS (
              SELECT v.*,row_number() OVER(PARTITION BY periodo ORDER BY id) rn FROM indicador_valor v
              WHERE planta_id=@id AND periodo IN (SELECT periodo FROM periods)
            ), metas AS (
              SELECT DISTINCT ON (periodo,indicador_id) periodo,indicador_id,valor,tipo_periodo FROM meta_indicador
              WHERE planta_id=@id AND periodo IN (SELECT periodo FROM periods) ORDER BY periodo,indicador_id,id
            ), items AS (
              SELECT v.id,coalesce(v.indicador_id,0) indicador_id,to_char(v.periodo,'YYYY-MM-DD') periodo,v.real,v.acumulado,v.override_valor,v.origem,
              i.id def_id,i.nome,i.unidade,i.meta,i.limite_verde,i.limite_amarelo,m.valor meta_periodo,m.tipo_periodo
              FROM ranked v LEFT JOIN indicador i ON i.id=v.indicador_id LEFT JOIN metas m ON m.periodo=v.periodo AND m.indicador_id=v.indicador_id
              WHERE v.rn<=8
            ) SELECT coalesce(jsonb_agg(to_jsonb(items) ORDER BY id),'[]') FROM items
            """,Long("id",id),Int("lim",Contract.Snapshots(dias))));
        var byPeriod=measures.Where(m=>m is not null).ToLookup(m=>String(m!["periodo"]));
        double anterior=-1;
        foreach(var snap in snapshots.OfType<JsonObject>()) {
            var oee=Number(snap["oee"]);
            snap["tendencia"]=Contract.Tendencia(snap["kpi_json"],oee,anterior); snap.Remove("kpi_json"); anterior=oee;
            snap["periodo"]=String(snap["periodo"])??"";
            snap["kpis"]=new JsonArray(byPeriod[String(snap["periodo"])].Select(m=>(JsonNode?)Kpi(m!,false)).ToArray());
        }
        return Metadata(new JsonObject{["planta"]=planta,["snapshots"]=snapshots});
    }
}
