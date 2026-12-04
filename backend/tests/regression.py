#!/usr/bin/env python3
"""Comparação estrita de contratos HTTP e JSON; exclui somente telemetria de nível superior."""
import argparse,json,urllib.request,urllib.error,pathlib,sys
VARIABLE={"tempo_ms","consultas_sql","ultimaRequisicaoEm","consultasAcumuladas"}
BASE=[("health","/health"),("reunioes","/api/reunioes"),("dashboard","/api/dashboard/1"),("piaps","/api/piaps"),("escalonamentos","/api/escalonamentos"),("resumo","/api/reunioes/1/resumo")]
EXTRA=[
"/api/reunioes?plantaId=1&nivel=n1&turno=A","/api/reunioes?turno=TARDE","/api/reunioes?turno=NOITE","/api/reunioes?turno=invalido","/api/reunioes?plantaId=999999",
"/api/reunioes?plantaId=abc","/api/reunioes?nivel=N9","/api/dashboard/2?dias=1","/api/dashboard/1?dias=30","/api/dashboard/1?dias=abc","/api/dashboard/999999","/api/dashboard/abc",
"/api/piaps?status=ABERTO&top3=sim","/api/piaps?top3=0","/api/piaps?top3=outro","/api/piaps?status=EM_TRATATIVA","/api/piaps?status=em%20tratativa",
"/api/escalonamentos?nivelOrigem=N1&nivelDestino=N2","/api/escalonamentos?nivelDestino=n5","/api/escalonamentos?nivelOrigem=N6","/api/escalonamentos?nivelDestino=N0",
"/api/reunioes/2/resumo","/api/reunioes/3/resumo","/api/reunioes/10/resumo","/api/reunioes/999999/resumo","/api/reunioes/abc/resumo","/rota-inexistente"]
def normalized(value):
    return {k:v for k,v in value.items() if k not in VARIABLE} if isinstance(value,dict) else value
def get(url, path):
    try:
        with urllib.request.urlopen(url+path,timeout=120) as r: return r.status,json.load(r)
    except urllib.error.HTTPError as e: return e.code,json.load(e)
def main():
    p=argparse.ArgumentParser();p.add_argument("--legacy",default="http://127.0.0.1:3300");p.add_argument("--new",default="http://127.0.0.1:3301");p.add_argument("--baseline",type=pathlib.Path,default=pathlib.Path("docs/benchmark/as-is/backend/responses"));p.add_argument("--out",type=pathlib.Path,required=True)
    a=p.parse_args(); results=[]
    def compare(name,path,expected,actual):
        ok=expected[0]==actual[0] and normalized(expected[1])==normalized(actual[1])
        result={"name":name,"path":path,"expected_http":expected[0],"actual_http":actual[0],"ok":ok}
        if not ok: result.update(expected=expected[1],actual=actual[1])
        results.append(result);print(f"{'PASS' if ok else 'FAIL'} {name} {path} HTTP {actual[0]}",flush=True)
    for name,path in BASE:
        actual=get(a.new,path);compare("baseline",path,(200,json.loads((a.baseline/(name+".json")).read_text())),actual)
    for path in [p for _,p in BASE]+EXTRA:
        compare("live",path,get(a.legacy,path),get(a.new,path))
    a.out.write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
    print(f"{sum(r['ok'] for r in results)}/{len(results)} comparações aprovadas")
    return 0 if all(r["ok"] for r in results) else 1
if __name__=="__main__": sys.exit(main())
