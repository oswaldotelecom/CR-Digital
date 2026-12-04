#!/usr/bin/env python3
"""Compara execuções da metodologia AS-IS, preservando toda a carga útil de domínio."""
import argparse,csv,json
from pathlib import Path
from regression import normalized
def main():
    p=argparse.ArgumentParser();p.add_argument("--as-is",type=Path,required=True);p.add_argument("--to-be",type=Path,required=True)
    a=p.parse_args(); a0,a1=a.as_is,a.to_be
    x={r["route"]:r for r in csv.DictReader((a0/"summary.csv").open())}
    y={r["route"]:r for r in csv.DictReader((a1/"summary.csv").open())}
    assert x.keys()==y.keys()
    metrics=["p50_ms","p95_ms","sql_median","api_cpu_seconds","api_cpu_core_pct","api_rss_peak_mib","requests_per_s"]
    rows=[]
    for name in x:
        r={"route":name,"as_is_success":x[name]["success"],"to_be_success":y[name]["success"],"as_is_requests":x[name]["requests"],"to_be_requests":y[name]["requests"]}
        for metric in metrics:
            v,w=float(x[name][metric]),float(y[name][metric])
            r[metric+"_as_is"]=v;r[metric+"_to_be"]=w;r[metric+"_reduction_pct"]=round((v-w)/v*100,2) if v else ""
        rows.append(r)
    with (a1/"comparison.csv").open("w",newline="") as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
    def load(base):
        ret={}
        for line in (base/"responses.jsonl").open():
            r=json.loads(line); req=r["request"];key=(req["route"],req["phase"],req["iteration"])
            assert key not in ret;ret[key]=(req["http"],normalized(r["response"]))
        return ret
    prev,new=load(a0),load(a1)
    assert prev.keys()==new.keys()
    failed=[key for key in prev if prev[key]!=new[key]]
    result=dict(comparisons=len(prev),passed=len(prev)-len(failed),failed=failed,measured=sum(k[1]=="measure" for k in prev),warmup=sum(k[1]=="warmup" for k in prev))
    (a1/"benchmark-equivalence.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result));return int(bool(failed))
if __name__=="__main__":raise SystemExit(main())
