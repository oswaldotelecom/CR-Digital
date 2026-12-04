#!/usr/bin/env python3
"""Coleta HTTP controlada (somente loopback). Executar apenas após autorização."""
from __future__ import annotations
import argparse, concurrent.futures, csv, hashlib, http.client, json, math, os
import pathlib, socket, statistics, threading, time, urllib.error, urllib.request
from datetime import datetime, timezone

# Reutiliza rotas, estrutura básica e percentil nearest-rank do AS-IS aprovado.
import sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/"as-is"/"backend"))
from benchmark import ROUTES, EXPECTED, percentile, proc, write_csv

VOLATILE = {"tempo_ms", "consultas_sql", "ultimaRequisicaoEm", "consultasAcumuladas"}
def utc(): return datetime.now(timezone.utc).isoformat()
def normalized(body):
    return {k:v for k,v in body.items() if k not in VOLATILE} if isinstance(body,dict) else body
def digest(body):
    return hashlib.sha256(json.dumps(normalized(body),sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

class UnixHTTP(http.client.HTTPConnection):
    def __init__(self, path):
        super().__init__("localhost", timeout=10)
        self.path=path
    def connect(self):
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)

def db_stats(container):
    """Read-only Docker stats, one-shot (no 2s blind spot)."""
    conn=UnixHTTP("/var/run/docker.sock")
    try:
        conn.request("GET",f"/containers/{container}/stats?stream=false&one-shot=true")
        response=conn.getresponse()
        if response.status!=200: raise RuntimeError(f"Docker stats HTTP {response.status}")
        data=json.load(response)
        mem=data["memory_stats"]
        inactive=mem.get("stats",{}).get("total_inactive_file",mem.get("stats",{}).get("inactive_file",0))
        return data["cpu_stats"]["cpu_usage"]["total_usage"]/1e9, max(0,mem["usage"]-inactive)/1048576
    finally: conn.close()

def request(url,name,path,i):
    start=time.perf_counter_ns(); status=None; data=None; error=""; payload=b""
    try:
        with urllib.request.urlopen(url+path,timeout=120) as r:
            status=r.status; payload=r.read()
    except urllib.error.HTTPError as e:
        status=e.code; payload=e.read(); error=f"HTTP {status}"
    except (OSError,ValueError) as e: error=type(e).__name__+": "+str(e)
    end=time.perf_counter_ns()
    try: data=json.loads(payload)
    except (ValueError,UnicodeError): pass
    ok=status==200 and isinstance(data,dict) and EXPECTED[name] in data
    if name=="health":
        ok=ok and data.get("status")=="ok" and data.get("banco")=="postgres" and data.get("servico")=="cr-digital-legado"
    if not ok and not error: error="Resposta fora do contrato esperado"
    sql=data.get("consultas_sql") if isinstance(data,dict) else None
    if not isinstance(sql,int) or isinstance(sql,bool) or sql<0: sql=None
    return dict(iteration=i,utc=utc(),http=status,latency_ms=(end-start)/1e6,ok=bool(ok),
                sql=sql,bytes=len(payload),error=error,contract_sha256=digest(data) if ok else None),data

def health_sql(before,after,successful,total):
    """Cumulative baseline/final probes outside measured interval.
    Final probe itself executes exactly one SQL, excluded. Never attribute concurrent deltas to individuals.
    """
    if successful!=total or not isinstance(before,int) or not isinstance(after,int) or after-before-1<0:
        return None
    delta=after-before-1
    # Both approved implementations execute one SQL per successful health. A mismatch means contamination or changed contract.
    return delta if delta==total else None

def summarize(rows,elapsed,cpu_start,cpu_end,mem_values,db_start,db_end,db_mem,health_total=None,is_health=False):
    good=[r for r in rows if r["ok"]]
    lat=[r["latency_ms"] for r in good]
    sql=[r["sql"] for r in rows if r["sql"] is not None]
    complete=len(sql)==len(rows)
    total_sql=health_total if is_health else sum(sql) if complete else None
    return dict(requests=len(rows),success=len(good),errors=len(rows)-len(good),
       error_rate_pct=100*(len(rows)-len(good))/len(rows),elapsed_s=elapsed,
       requests_per_s=len(rows)/elapsed,success_per_s=len(good)/elapsed,
       p50_ms=percentile(lat,.50),p95_ms=percentile(lat,.95),p99_ms=percentile(lat,.99) if len(lat)>=100 else None,
       sql_total=total_sql,sql_per_request=total_sql/len(rows) if total_sql is not None else None,
       sql_coverage=len(rows) if is_health and total_sql is not None else 0 if is_health else len(sql),
       sql_min=None if is_health else min(sql,default=None),sql_max=None if is_health else max(sql,default=None),
       api_cpu_seconds=cpu_end-cpu_start,api_cpu_core_pct=(cpu_end-cpu_start)/elapsed*100,
       api_rss_start_mib=mem_values[0],api_rss_peak_mib=max(mem_values),api_rss_end_mib=mem_values[-1],
       db_cpu_seconds=db_end-db_start,db_cpu_core_pct=(db_end-db_start)/elapsed*100,
       db_mem_start_mib=db_mem[0],db_mem_peak_sampled_mib=max(db_mem),db_mem_end_mib=db_mem[-1])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--execute-approved",action="store_true",help="Confirma autorização expressa para executar carga")
    p.add_argument("--url",default="http://127.0.0.1:3300",choices=["http://127.0.0.1:3300"])
    p.add_argument("--pid",required=True,type=int)
    p.add_argument("--db-container",default="pgr-postgres")
    p.add_argument("--out",required=True,type=pathlib.Path)
    p.add_argument("--version",required=True,choices=["as-is","to-be"])
    p.add_argument("--profile",required=True,choices=["backend-control","integrated"])
    p.add_argument("--round",required=True,type=int)
    p.add_argument("--concurrency",required=True,type=int,choices=[1,4])
    p.add_argument("--warmup",type=int,default=12)
    p.add_argument("--repeat",type=int,default=200)
    a=p.parse_args()
    if not a.execute_approved: p.error("Carga não autorizada; aguarde Tech Lead")
    if a.round<1 or a.warmup<1 or a.repeat<100: p.error("round/warmup positivos, repeat >=100 para p99")
    if a.out.exists(): p.error("Diretório de resultado já existe; não sobrescreva")
    a.out.mkdir(parents=True)
    manifest=dict(version=a.version,profile=a.profile,round=a.round,concurrency=a.concurrency,warmup=a.warmup,repeat=a.repeat,
                 url=a.url,db_container=a.db_container,api_pid=a.pid,started_utc=utc(),routes=ROUTES)
    (a.out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    all_rows=[]; summaries=[]; resource_rows=[]
    def batch(pool,name,path,total):
        # Futures are replenished by fixed-size executor; time is measured only inside each worker.
        return list(pool.map(lambda i:request(a.url,name,path,i),range(1,total+1)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.concurrency) as pool, (a.out/"responses.jsonl").open("w") as raw:
        for name,path in ROUTES:
            warm=batch(pool,name,path,a.warmup)
            if not all(r["ok"] for r,_ in warm): raise RuntimeError(f"Aquecimento falhou: {name}; não medir cenário")
            before=None
            if name=="health":
                r,d=request(a.url,name,path,0)
                if not r["ok"]: raise RuntimeError("Sonda inicial de health falhou")
                before=d.get("consultasAcumuladas")
            sample_start=utc(); cpu0,rss0=proc(a.pid); db0,dm0=db_stats(a.db_container)
            samples=[]; stop=threading.Event(); monitor_errors=[]
            def monitor():
                while not stop.wait(.2):
                    try:
                        c,m=proc(a.pid); dc,dm=db_stats(a.db_container)
                        samples.append((utc(),c,m,dc,dm))
                    except Exception as e:
                        monitor_errors.append(str(e)); return
            thread=threading.Thread(target=monitor,daemon=True);thread.start()
            t0=time.perf_counter()
            try: results=batch(pool,name,path,a.repeat)
            finally:
                elapsed=time.perf_counter()-t0;stop.set();thread.join()
            cpu1,rss1=proc(a.pid);db1,dm1=db_stats(a.db_container); sample_end=utc()
            if monitor_errors: raise RuntimeError("Monitor falhou: "+monitor_errors[0])
            if cpu1<cpu0 or db1<db0: raise RuntimeError("Contador CPU zerado/reiniciado")
            health_total=None
            if name=="health":
                r,d=request(a.url,name,path,0)
                after=d.get("consultasAcumuladas") if r["ok"] else None
                health_total=health_sql(before,after,sum(r["ok"] for r,_ in results),a.repeat)
            for phase,items in [("warmup",warm),("measure",results)]:
                for row,body in items:
                    row.update(route=name,path=path,phase=phase)
                    all_rows.append(row);raw.write(json.dumps({"request":row,"response":body},ensure_ascii=False)+"\n")
            raw.flush()
            for label,c,m,dc,dm in [(sample_start,cpu0,rss0,db0,dm0),*samples,(sample_end,cpu1,rss1,db1,dm1)]:
                resource_rows.append(dict(route=name,utc=label,api_cpu_s=c,api_rss_mib=m,db_cpu_s=dc,db_mem_mib=dm))
            summary=dict(route=name,path=path,**summarize([r for r,_ in results],elapsed,cpu0,cpu1,[rss0,*[s[2] for s in samples],rss1],db0,db1,[dm0,*[s[4] for s in samples],dm1],health_total,name=="health"))
            summaries.append(summary);print(json.dumps(summary),flush=True)
            write_csv(a.out/"requests.csv",all_rows);write_csv(a.out/"resources.csv",resource_rows);write_csv(a.out/"summary.csv",summaries)
    manifest.update(finished_utc=utc(),complete=True)
    (a.out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    # A complete measurement with HTTP errors remains valid evidence; compare.py signals quality failure.
    return 0
if __name__=="__main__": raise SystemExit(main())
