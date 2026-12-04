"""Testes exclusivamente sintéticos, sem HTTP, Docker ou banco."""
import unittest, tempfile, json, csv, pathlib, io
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock, patch
from resources import parse_db_stats, WindowsResources, LinuxResources, docker_named_pipe, resource_monitor
from collect import percentile, health_sql, normalized, summarize, ROUTES, write_csv
from compare import gain, compare, METRICS

class PreparationTests(unittest.TestCase):
    def test_percentiles(self):
        numbers=list(range(1,201))
        self.assertEqual(percentile(numbers,.50),100)
        self.assertEqual(percentile(numbers,.95),190)
        self.assertEqual(percentile(numbers,.99),198)
        self.assertIsNone(percentile([], .99))
    def test_health_aggregate(self):
        self.assertEqual(health_sql(10,211,200,200),200)
        self.assertIsNone(health_sql(10,212,200,200))
        self.assertIsNone(health_sql(10,211,199,200))
        self.assertIsNone(health_sql(10,None,200,200))
    def test_normalize(self):
        self.assertEqual(normalized({"consultas_sql":1,"itens":[{"id":3,"criado_em":"x"}]}),
                         {"itens":[{"id":3,"criado_em":"x"}]})
    def test_metrics(self):
        rows=[{"ok":True,"latency_ms":1,"sql":2},{"ok":False,"latency_ms":120,"sql":None}]
        r=summarize(rows,2,0,1,[10,12,11],0,2,[20,25,21])
        self.assertIsNone(r["p99_ms"])
        self.assertEqual(r["error_rate_pct"],50)
        self.assertEqual(r["requests_per_s"],1)
        self.assertEqual(r["success_per_s"],.5)
        self.assertEqual(r["sql_coverage"],1)
        self.assertIsNone(r["sql_total"])
        self.assertEqual(r["api_rss_peak_mib"],12)
    def test_health_metrics(self):
        rows=[{"ok":True,"latency_ms":1,"sql":None}]*2
        r=summarize(rows,2,0,1,[10,11],0,2,[20,21],2,True)
        self.assertEqual(r["sql_per_request"],1)
        self.assertIsNone(r["sql_min"])
        self.assertEqual(r["sql_coverage"],2)
    def test_gain(self):
        self.assertEqual(gain("p99_ms",10,5),50)
        self.assertEqual(gain("requests_per_s",10,20),100)
        self.assertEqual(gain("p95_ms",10,15),-50)
        self.assertIsNone(gain("error_rate_pct",0,0))
        self.assertIsNone(gain("sql_per_request",None,0))
    def test_docker_stats_cgroup_v1_v2(self):
        for cache in ("total_inactive_file","inactive_file"):
            fixture={"cpu_stats":{"cpu_usage":{"total_usage":2_000_000_000}},
                     "memory_stats":{"usage":10*1048576,"stats":{cache:3*1048576}}}
            self.assertEqual(parse_db_stats(fixture),(2,7))
        fixture["memory_stats"]["stats"]={}
        with self.assertRaises(ValueError): parse_db_stats(fixture)
    def test_windows_resources_mocked(self):
        process=Mock()
        process.is_running.return_value=True
        process.create_time.return_value=123
        process.cpu_times.return_value=SimpleNamespace(user=3,system=2)
        process.memory_info.return_value=SimpleNamespace(rss=8*1048576)
        client=Mock()
        client.info.return_value={"OSType":"linux"}
        client.inspect_container.return_value={"Id":"fixture-id"}
        client.stats.return_value={"cpu_stats":{"cpu_usage":{"total_usage":1_000_000_000}},
            "memory_stats":{"usage":4*1048576,"stats":{"inactive_file":1048576}}}
        adapter=WindowsResources(42,"fixture",process=process,client=client)
        self.assertEqual(adapter.api(),(5,8))
        self.assertEqual(adapter.db(),(1,3))
        client.stats.assert_called_once_with("fixture-id",stream=False,one_shot=True)
        process.create_time.return_value=456
        with self.assertRaises(RuntimeError): adapter.api()
        adapter.close()
        client.close.assert_called_once()
    def test_windows_rejects_wrong_container_os(self):
        process=Mock();client=Mock();client.info.return_value={"OSType":"windows"}
        with self.assertRaises(RuntimeError): WindowsResources(1,"fixture",process=process,client=client)
        client.close.assert_called_once()
    def test_docker_context_named_pipe(self):
        with patch.dict("resources.os.environ",{},clear=True), patch("resources.subprocess.check_output",side_effect=["desktop-linux\n","npipe:////./pipe/dockerDesktopLinuxEngine\n"]):
            self.assertEqual(docker_named_pipe(),"npipe:////./pipe/dockerDesktopLinuxEngine")
        with patch.dict("resources.os.environ",{"DOCKER_HOST":"tcp://remote:2375"},clear=True):
            with self.assertRaises(RuntimeError): docker_named_pipe()
    def test_windows_dispatch_does_not_read_proc(self):
        proc=Mock()
        with patch("resources.os.name","nt"), patch("resources.WindowsResources") as adapter:
            self.assertIs(resource_monitor(42,"fixture",proc),adapter.return_value)
            adapter.assert_called_once_with(42,"fixture")
            proc.assert_not_called()
    def test_utf8_csv_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)/"test.csv"
            write_csv(path,[{"texto":"Ação — 工場"}])
            self.assertIn("Ação — 工場",path.read_text(encoding="utf-8"))
    def test_linux_resources_reuses_proc(self):
        proc=Mock(return_value=(1,2))
        adapter=LinuxResources(42,"fixture",proc)
        self.assertEqual(adapter.api(),(1,2));proc.assert_called_once_with(42)
        with patch("resources.linux_db_stats",return_value=(3,4)) as stats:
            self.assertEqual(adapter.db(),(3,4));stats.assert_called_once_with("fixture")
    def test_compare_synthetic_artifacts(self):
        # Apenas fixtures artificiais em diretório temporário, sem registrar métricas de desempenho.
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            (root/"complete").touch()
            for c in (1,4):
                for rnd in (1,2,3):
                    for version in ("as-is","to-be"):
                        d=root/f"round-{rnd}-c{c}-{version}";d.mkdir()
                        manifest=dict(complete=True,profile="backend-control",round=rnd,concurrency=c,warmup=1,repeat=1,url="loopback-fixture",routes=ROUTES,db_container="fixture",version=version,platform="windows",api_resource_method="psutil-process-times-working-set",db_resource_method="docker-npipe-one-shot")
                        (d/"manifest.json").write_text(json.dumps(manifest))
                        rows=[dict(route=n,**{m:0 if m=="error_rate_pct" else 1 for m in METRICS}) for n,_ in ROUTES]
                        write_csv(d/"summary.csv",rows)
                        with (d/"responses.jsonl").open("w") as f:
                            for n,_ in ROUTES:
                                for phase in ("warmup","measure"):
                                    f.write(json.dumps({"request":{"route":n,"phase":phase,"iteration":1,"http":200},"response":{"fixture":n,"tempo_ms":1 if version=="as-is" else 2}})+"\n")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(compare(root),0)
            with (root/"comparison-summary.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),12)
            self.assertEqual(len(json.loads((root/"equivalence.json").read_text())),36)
            changed=root/"round-1-c1-to-be"/"manifest.json"
            manifest=json.loads(changed.read_text());manifest["platform"]="linux";changed.write_text(json.dumps(manifest))
            with self.assertRaises(ValueError): compare(root)

if __name__=="__main__": unittest.main()
