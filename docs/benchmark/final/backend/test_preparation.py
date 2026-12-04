"""Testes exclusivamente sintéticos, sem HTTP, Docker ou banco."""
import unittest, tempfile, json, csv, pathlib, io
from contextlib import redirect_stdout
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
    def test_compare_synthetic_artifacts(self):
        # Apenas fixtures artificiais em diretório temporário, sem registrar métricas de desempenho.
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            (root/"complete").touch()
            for c in (1,4):
                for rnd in (1,2,3):
                    for version in ("as-is","to-be"):
                        d=root/f"round-{rnd}-c{c}-{version}";d.mkdir()
                        manifest=dict(complete=True,profile="backend-control",round=rnd,concurrency=c,warmup=1,repeat=1,url="loopback-fixture",routes=ROUTES,db_container="fixture",version=version)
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
if __name__=="__main__": unittest.main()
