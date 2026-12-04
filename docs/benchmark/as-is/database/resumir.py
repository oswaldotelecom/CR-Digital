"""Deriva resumo.tsv e massa.csv dos resultados brutos, sem escrever no banco."""
import csv
import json
import pathlib
import re
import statistics
import sys

out = pathlib.Path(sys.argv[1])
root = pathlib.Path(__file__).resolve().parents[4]
rows = list(csv.DictReader((out / 'medicoes.csv').open()))

def walk(node):
    yield node
    for child in node.get('Plans', []):
        yield from walk(child)

with (out / 'resumo.tsv').open('w') as f:
    print('consulta\tprimeira_ms\tmediana_2a6_ms\tmin_ms\tmax_ms\tlinhas\thits\treads\tvarredura\tremovidas', file=f)
    for q in dict.fromkeys(r['consulta'] for r in rows):
        rs = [r for r in rows if r['consulta'] == q]
        vals = [float(r['execution_ms']) for r in rs[1:]]
        plan = json.loads((out / f'{q}-6.json').read_text())[0]['Plan']
        nodes = list(walk(plan))
        rem = sum(n.get('Rows Removed by Filter', 0) * n.get('Actual Loops', 1) for n in nodes)
        print(q, rs[0]['execution_ms'], f'{statistics.median(vals):.3f}',
              min(vals), max(vals), rs[-1]['rows'], rs[-1]['shared_hit'],
              rs[-1]['shared_read'], ' / '.join(n['Node Type'] for n in nodes),
              rem, sep='\t', file=f)

s = (out / 'inventario.log').read_text()
actual = {k: int(v) for k, v in re.findall(r'^\s*(\w+)\s*\|\s*(\d+)\s*$', s, re.M)
          if (root / 'sql/dados' / (k + '.csv')).exists()}
with (out / 'massa.csv').open('w') as f:
    w = csv.writer(f)
    w.writerow(['tabela', 'csv', 'postgres', 'diferenca'])
    expected, loaded = 0, 0
    for p in sorted((root / 'sql/dados').glob('*.csv')):
        with p.open(newline='') as src:
            n = sum(1 for _ in csv.reader(src)) - 1
        a = actual[p.stem]
        w.writerow([p.stem, n, a, a - n])
        expected += n
        loaded += a
    w.writerow(['TOTAL', expected, loaded, loaded - expected])
