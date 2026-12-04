#!/usr/bin/env python3
"""Benchmark HTTP sequencial; Python 3 stdlib, Linux /proc, Docker opcional."""
import argparse, csv, json, math, pathlib, statistics, subprocess, threading, time, urllib.request, urllib.error, os
from datetime import datetime, timezone
ROUTES = [
 ("health", "/health"), ("reunioes", "/api/reunioes"),
 ("dashboard", "/api/dashboard/1"), ("piaps", "/api/piaps"),
 ("escalonamentos", "/api/escalonamentos"), ("resumo", "/api/reunioes/1/resumo"),
]
EXPECTED={"health":"status","reunioes":"itens","dashboard":"snapshots","piaps":"itens","escalonamentos":"itens","resumo":"reuniao"}
def now(): return datetime.now(timezone.utc).isoformat()
def percentile(vals,p):
    return sorted(vals)[math.ceil(len(vals)*p)-1] if vals else None
def proc(pid):
    stat=pathlib.Path(f"/proc/{pid}/stat").read_text().rsplit(")",1)[1].split()
    return (int(stat[11])+int(stat[12]))/os.sysconf("SC_CLK_TCK"), int(stat[21])*os.sysconf("SC_PAGE_SIZE")/1048576
def write_csv(path, rows):
    if rows:
        with path.open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--url",default="http://127.0.0.1:3300")
    p.add_argument("--pid",type=int,required=True,help="PID do processo da API (não o shell)")
    p.add_argument("--out",type=pathlib.Path,required=True)
    p.add_argument("--warmup",type=int,default=3)
    p.add_argument("--repeat",type=int,default=30)
    p.add_argument("--db-container",default="pgr-postgres")
    a=p.parse_args()
    if a.warmup<1 or a.repeat<1: p.error("warmup e repeat devem ser positivos")
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"responses").mkdir(exist_ok=True)
    rows=[]; samples=[]; summaries=[]; db_samples=[]; stage={"route":"startup","phase":"setup"}
    stop=threading.Event()
    def monitor():
        while not stop.is_set():
            try:
                cpu,rss=proc(a.pid)
                samples.append(dict(utc=now(),route=stage["route"],phase=stage["phase"],cpu_seconds=cpu,rss_mib=rss))
            except (OSError,ValueError): break
            stop.wait(.1)
    def db_monitor():
        while not stop.is_set():
            route,phase=stage["route"],stage["phase"]
            try:
                raw=subprocess.check_output(["docker","stats","--no-stream","--format","{{json .}}",a.db_container],text=True,timeout=10)
                d=json.loads(raw)
                db_samples.append(dict(utc=now(),route_start=route,phase_start=phase,route_end=stage["route"],phase_end=stage["phase"],cpu=d["CPUPerc"],memory=d["MemUsage"]))
            except Exception as e:
                print("Monitor Docker:",type(e).__name__,str(e),flush=True); break
    for target in (monitor,db_monitor):
        threading.Thread(target=target,daemon=True).start()
    previous_health=None
    with (a.out/"responses.jsonl").open("w") as raw:
        try:
            for name,path in ROUTES:
                for phase,total in (("warmup",a.warmup),("measure",a.repeat)):
                    stage.update(route=name,phase=phase)
                    start_cpu,start_rss=proc(a.pid); t0=time.perf_counter()
                    for i in range(1,total+1):
                        start=time.perf_counter(); status=None; payload=b""; error=""
                        try:
                            with urllib.request.urlopen(a.url+path,timeout=120) as response:
                                status=response.status; payload=response.read()
                        except urllib.error.HTTPError as e:
                            status=e.code; payload=e.read(); error=str(e)
                        except Exception as e: error=f"{type(e).__name__}: {e}"
                        ms=(time.perf_counter()-start)*1000
                        try: data=json.loads(payload)
                        except (ValueError,UnicodeError): data={}
                        ok=status==200 and isinstance(data,dict) and EXPECTED[name] in data
                        if name=="health": ok=ok and data.get("status")=="ok" and data.get("banco")=="postgres"
                        if not ok and not error: error="Resposta fora do contrato esperado"
                        sql=data.get("consultas_sql") if isinstance(data,dict) else None
                        if name=="health" and isinstance(data,dict):
                            current=data.get("consultasAcumuladas")
                            if isinstance(current,int) and previous_health is not None: sql=current-previous_health
                            if isinstance(current,int): previous_health=current
                        row=dict(route=name,path=path,phase=phase,iteration=i,utc=now(),http=status,latency_ms=round(ms,3),server_ms=data.get("tempo_ms") if isinstance(data,dict) else None,sql=sql,bytes=len(payload),ok=bool(ok),error=error)
                        rows.append(row)
                        raw.write(json.dumps({"request":row,"response":data if data else payload.decode(errors="replace")},ensure_ascii=False)+"\n"); raw.flush()
                        if phase=="measure" and i==1:
                            (a.out/"responses"/f"{name}.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
                    elapsed=time.perf_counter()-t0; end_cpu,end_rss=proc(a.pid)
                    if phase=="measure":
                        rr=[r for r in rows if r["route"]==name and r["phase"]=="measure"]
                        success=[r for r in rr if r["ok"]]
                        latency=[r["latency_ms"] for r in success]; sqls=[r["sql"] for r in success if isinstance(r["sql"],int)]
                        rss=[s["rss_mib"] for s in samples if s["route"]==name and s["phase"]=="measure"]+[start_rss,end_rss]
                        summary=dict(route=name,path=path,requests=len(rr),success=len(success),errors=len(rr)-len(success),p50_ms=percentile(latency,.50),p95_ms=percentile(latency,.95),min_ms=min(latency,default=None),max_ms=max(latency,default=None),sql_min=min(sqls,default=None),sql_median=statistics.median(sqls) if sqls else None,sql_max=max(sqls,default=None),elapsed_s=round(elapsed,3),requests_per_s=round(len(rr)/elapsed,3),api_cpu_seconds=round(end_cpu-start_cpu,3),api_cpu_core_pct=round((end_cpu-start_cpu)/elapsed*100,2),api_rss_start_mib=round(start_rss,2),api_rss_peak_mib=round(max(rss),2),api_rss_end_mib=round(end_rss,2))
                        summaries.append(summary); print(json.dumps(summary,ensure_ascii=False),flush=True)
        finally:
            stop.set()
            write_csv(a.out/"requests.csv",rows); write_csv(a.out/"resources-api.csv",samples); write_csv(a.out/"resources-db.csv",db_samples); write_csv(a.out/"summary.csv",summaries)
    return 0 if len(summaries)==6 and all(s["errors"]==0 for s in summaries) else 1
if __name__=="__main__": raise SystemExit(main())
