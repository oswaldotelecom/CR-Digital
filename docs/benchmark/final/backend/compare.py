#!/usr/bin/env python3
"""Gera comparação pareada por rodada e resumo (mediana das métricas por rodada)."""
import argparse,csv,json,pathlib,statistics
from collect import ROUTES, normalized, write_csv

METRICS=["p50_ms","p95_ms","p99_ms","requests_per_s","success_per_s","error_rate_pct","sql_per_request","api_cpu_seconds","api_cpu_core_pct","api_rss_peak_mib","db_cpu_seconds","db_cpu_core_pct","db_mem_peak_sampled_mib"]
def numeric(row,key):
    value=row[key]
    return float(value) if value not in ("",None) else None
def gain(metric,a,b):
    if a is None or b is None or a==0: return None
    return round(100*(b-a)/a if metric in ("requests_per_s","success_per_s") else 100*(a-b)/a,2)
def read_run(path):
    manifest=json.loads((path/"manifest.json").read_text(encoding="utf-8"))
    if not manifest.get("complete"): raise ValueError(f"Execução incompleta: {path}")
    with (path/"summary.csv").open(encoding="utf-8") as source:
        summaries={r["route"]:r for r in csv.DictReader(source)}
    records={}
    with (path/"responses.jsonl").open(encoding="utf-8") as source:
        for line in source:
            item=json.loads(line);req=item["request"]
            key=(req["route"],req["phase"],req["iteration"])
            if key in records: raise ValueError(f"Chave duplicada: {key}")
            records[key]=(req["http"],normalized(item["response"]))
    expected={(name,phase,i) for name,_ in ROUTES for phase,count in [("warmup",manifest["warmup"]),("measure",manifest["repeat"])] for i in range(1,count+1)}
    if records.keys()!=expected or summaries.keys()!={n for n,_ in ROUTES}: raise ValueError(f"Amostras incompletas: {path}")
    return manifest,summaries,records
def compare(root):
    if not (root/"complete").exists(): raise ValueError("Execução sem integridade final confirmada")
    rows=[];equivalence=[];profiles=set(); resource_methods=set()
    for c in (1,4):
        for round in (1,2,3):
            a,x,ar=read_run(root/f"round-{round}-c{c}-as-is")
            b,y,br=read_run(root/f"round-{round}-c{c}-to-be")
            for key in ("profile","round","concurrency","warmup","repeat","url","routes","db_container","platform","api_resource_method","db_resource_method"):
                if a[key]!=b[key]: raise ValueError(f"Condições divergentes: {key}")
            if a["version"]!="as-is" or b["version"]!="to-be" or a["round"]!=round or a["concurrency"]!=c:
                raise ValueError("Manifesto incompatível com rodada")
            profiles.add(a["profile"])
            resource_methods.add((a["platform"],a["api_resource_method"],a["db_resource_method"]))
            for name,_ in ROUTES:
                keys=[k for k in ar if k[0]==name and k[1]=="measure"]
                failed=[k[2] for k in keys if ar[k]!=br[k] or ar[k][0]!=200]
                equivalence.append(dict(profile=a["profile"],concurrency=c,round=round,route=name,compared=len(keys),equal=len(keys)-len(failed),failed=failed))
                row=dict(profile=a["profile"],platform=a["platform"],api_resource_method=a["api_resource_method"],db_resource_method=a["db_resource_method"],concurrency=c,round=round,route=name)
                for metric in METRICS:
                    u,v=numeric(x[name],metric),numeric(y[name],metric)
                    row.update({metric+"_as_is":u,metric+"_to_be":v,metric+"_gain_pct":gain(metric,u,v)})
                rows.append(row)
    if len(profiles)!=1: raise ValueError("Não misture perfis no mesmo relatório")
    if len(resource_methods)!=1: raise ValueError("Não misture plataformas/métodos de recursos")
    write_csv(root/"comparison-rounds.csv",rows)
    aggregate=[]
    for c in (1,4):
        for name,_ in ROUTES:
            subset=[r for r in rows if r["concurrency"]==c and r["route"]==name]
            platform,api_method,db_method=next(iter(resource_methods))
            result=dict(profile=next(iter(profiles)),platform=platform,api_resource_method=api_method,db_resource_method=db_method,concurrency=c,route=name,rounds=len(subset))
            for metric in METRICS:
                vals=[[r[metric+"_"+v] for r in subset] for v in ("as_is","to_be")]
                u,v=[statistics.median(a) if all(x is not None for x in a) else None for a in vals]
                result.update({metric+"_as_is":u,metric+"_to_be":v,metric+"_gain_pct":gain(metric,u,v)})
            aggregate.append(result)
    write_csv(root/"comparison-summary.csv",aggregate)
    (root/"equivalence.json").write_text(json.dumps(equivalence,indent=2)+"\n",encoding="utf-8")
    errors=any(x["failed"] for x in equivalence) or any(r["error_rate_pct_"+v]!=0 or r["sql_per_request_"+v] is None for r in rows for v in ("as_is","to_be"))
    print("Comparação gerada; divergências="+str(errors))
    return int(errors)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=pathlib.Path);raise SystemExit(compare(p.parse_args().root))
