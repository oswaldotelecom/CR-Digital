#!/usr/bin/env python3
"""Rodada suplementar: contadores Docker de CPU (ns) e memória em limites de fase.
Não substitui nem modifica amostras AS-IS/TO-BE principais.
"""
import argparse,csv,json,subprocess,time,urllib.request
from pathlib import Path
ROUTES=["/health","/api/reunioes","/api/dashboard/1","/api/piaps","/api/escalonamentos","/api/reunioes/1/resumo"]
def stats(container):
    x=json.loads(subprocess.check_output(["curl","-fsS","--unix-socket","/var/run/docker.sock",f"http://localhost/containers/{container}/stats?stream=false&one-shot=true"]))
    m=x["memory_stats"]
    return x["cpu_stats"]["cpu_usage"]["total_usage"],(m["usage"]-m.get("stats",{}).get("inactive_file",0))/1048576
def main():
    p=argparse.ArgumentParser();p.add_argument("--legacy",default="http://127.0.0.1:3301");p.add_argument("--new",default="http://127.0.0.1:3300");p.add_argument("--container",default="pgr-postgres");p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();rows=[]
    for label,url in [("as-is",a.legacy),("to-be",a.new)]:
        for route in ROUTES:
            def request():
                with urllib.request.urlopen(url+route,timeout=120) as response:
                    assert response.status==200
                    response.read()
            for _ in range(3):request()
            start_cpu,start_mem=stats(a.container); start=time.monotonic()
            for _ in range(30):request()
            elapsed=time.monotonic()-start;end_cpu,end_mem=stats(a.container)
            row=dict(version=label,path=route,requests=30,elapsed_s=round(elapsed,6),db_cpu_s=round((end_cpu-start_cpu)/1e9,6),db_mem_start_mib=round(start_mem,2),db_mem_end_mib=round(end_mem,2))
            rows.append(row);print(row,flush=True)
    with a.out.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=="__main__":main()
