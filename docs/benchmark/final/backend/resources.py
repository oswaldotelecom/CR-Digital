"""Adaptadores de recursos: Linux original e Windows nativo (Docker named pipe)."""
import http.client
import json
import os
import socket
import subprocess

class UnixHTTP(http.client.HTTPConnection):
    def __init__(self, path):
        super().__init__("localhost", timeout=10)
        self.path=path
    def connect(self):
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)

def parse_db_stats(data):
    """Mesma métrica de contêiner Linux em ambas as plataformas; não inventa zeros."""
    mem=data["memory_stats"]
    stats=mem["stats"]
    inactive=stats.get("total_inactive_file",stats.get("inactive_file"))
    if inactive is None:
        raise ValueError("Docker stats sem contador inactive_file (esperado contêiner Linux)")
    return data["cpu_stats"]["cpu_usage"]["total_usage"]/1e9, max(0,mem["usage"]-inactive)/1048576

def linux_db_stats(container):
    conn=UnixHTTP("/var/run/docker.sock")
    try:
        conn.request("GET",f"/containers/{container}/stats?stream=false&one-shot=true")
        response=conn.getresponse()
        if response.status!=200: raise RuntimeError(f"Docker stats HTTP {response.status}")
        return parse_db_stats(json.load(response))
    finally: conn.close()

def docker_named_pipe():
    """Segue o contexto Docker CLI ativo; recusa daemon remoto/TCP."""
    if os.environ.get("DOCKER_HOST") and not os.environ.get("DOCKER_CONTEXT"):
        endpoint=os.environ["DOCKER_HOST"]
    else:
        context=subprocess.check_output(["docker","context","show"],text=True,timeout=10).strip()
        endpoint=subprocess.check_output(
            ["docker","context","inspect",context,"--format","{{.Endpoints.docker.Host}}"],
            text=True,timeout=10).strip()
    if not endpoint.lower().startswith("npipe:////./pipe/"):
        raise RuntimeError("Windows: selecione um contexto Docker Desktop local com named pipe")
    return endpoint

class LinuxResources:
    platform="linux"
    api_method="proc-stat-rss"
    db_method="docker-unix-one-shot"
    def __init__(self,pid,container,proc_reader):
        self.pid=pid
        self.container=container
        self.proc_reader=proc_reader
    def api(self): return self.proc_reader(self.pid)
    def db(self): return linux_db_stats(self.container)
    def close(self): pass

class WindowsResources:
    platform="windows"
    api_method="psutil-process-times-working-set"
    db_method="docker-npipe-one-shot"
    def __init__(self,pid,container,*,process=None,client=None):
        # Imports adiados: nenhuma dependência extra no caminho Linux.
        if process is None:
            import psutil
            process=psutil.Process(pid)
        if client is None:
            import docker
            client=docker.APIClient(base_url=docker_named_pipe(),version="auto",timeout=10)
        self.process=process
        self.created=process.create_time()
        self.client=client
        try:
            if self.client.info()["OSType"]!="linux":
                raise RuntimeError("Docker Desktop deve usar contêineres Linux para PostgreSQL")
            self.container=self.client.inspect_container(container)["Id"]
        except Exception:
            self.client.close()
            raise
    def api(self):
        if not self.process.is_running() or self.process.create_time()!=self.created:
            raise RuntimeError("Processo da API encerrado ou substituído")
        times=self.process.cpu_times()
        return times.user+times.system,self.process.memory_info().rss/1048576
    def db(self):
        return parse_db_stats(self.client.stats(self.container,stream=False,one_shot=True))
    def close(self): self.client.close()

def resource_monitor(pid,container,proc_reader):
    if os.name=="nt": return WindowsResources(pid,container)
    if os.name=="posix" and os.path.isdir("/proc"): return LinuxResources(pid,container,proc_reader)
    raise RuntimeError("Plataforma não suportada; use Windows nativo ou Linux")
