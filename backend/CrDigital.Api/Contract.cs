using System.Globalization;
using System.Text.RegularExpressions;
using System.Text.Json.Nodes;
namespace CrDigital.Api;
public sealed class ContractException(int status, object body):Exception {
    public int Status {get;}=status;
    public object Body {get;}=body;
}
public static class Contract {
    public static long Id(string? value,string error) {
        if (value is null || !Regex.IsMatch(value.Trim(),@"^[0-9]+$") || !long.TryParse(value.Trim(),out var n))
            throw new ContractException(400,new {erro=error});
        return n;
    }
    public static string? Nivel(string? value,string name) {
        if(string.IsNullOrWhiteSpace(value)) return null;
        var n=value.Trim().ToUpperInvariant();
        if(!Regex.IsMatch(n,"^N[1-5]$"))
            throw new ContractException(400,name=="nivel" ? new {erro="nivel inválido",valores_aceitos=new[]{"N1","N2","N3","N4","N5"}} : (object)new {erro=name+" inválido"});
        return n;
    }
    public static string? Status(string? value) {
        if(string.IsNullOrWhiteSpace(value)) return null;
        var st=value.Trim().ToUpperInvariant();
        if(!Regex.IsMatch(st,"^[A-Z0-9_]+$")) throw new ContractException(400,new {erro="Filtro de status inválido"});
        return st;
    }
    public static int Snapshots(string? dias)=>int.TryParse(dias,out var n)&&n>=1&&n<=30?n:10;
    public static string? Turno(string? t)=>t?.Trim().ToUpperInvariant() switch {"A" or "MANHA"=>"A","B" or "TARDE"=>"B","C" or "NOITE"=>"C",_=>null};
    public static bool? Top3(string? t)=>t?.Trim().ToLowerInvariant() switch {"true" or "1" or "sim"=>true,"false" or "0" or "nao"=>false,_=>null};
    public static double? Numero(string? s) {
        if(string.IsNullOrWhiteSpace(s)) return null;
        return double.TryParse(s.Trim(),NumberStyles.Any,CultureInfo.InvariantCulture,out var n) ||
          double.TryParse(s.Trim().Replace(",","."),NumberStyles.Any,CultureInfo.InvariantCulture,out n) ? n:null;
    }
    public static string Semaforo(string nome,double valor,double verde,double amarelo,bool resumo=false) {
        if(nome=="OEE") {
            // Preserva deliberadamente a regra histórica distinta do resumo.
            if(resumo) return valor<amarelo ? (valor>=verde?"AMARELO":"VERMELHO") : "VERDE";
            return valor>=verde?"VERDE":valor>=amarelo?"AMARELO":"VERMELHO";
        }
        return valor<=verde?"VERDE":valor<=amarelo?"AMARELO":"VERMELHO";
    }
    public static string Tendencia(JsonNode? raw,double atual,double anterior) {
        if(raw is not JsonObject o) return "ESTAVEL";
        var prop=o.ContainsKey("tendencia")?o["tendencia"]:o["trend"];
        if(prop is null) return "ESTAVEL";
        if(prop is JsonValue v && v.TryGetValue<string>(out var s)) return string.IsNullOrWhiteSpace(s)?"ESTAVEL":s;
        return anterior<0?"ESTAVEL":atual>anterior+.5?"MELHORA":atual<anterior-.5?"QUEDA":"ESTAVEL";
    }
}
