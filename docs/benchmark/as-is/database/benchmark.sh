#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(git -C "$DIR" rev-parse --show-toplevel)"
cd "$ROOT"
OUT="${1:-$DIR/resultados}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
db() { docker compose exec -T pgr-postgres psql -X -v ON_ERROR_STOP=1 -U "${PGR_DB_USER:-pgr_dev}" -d "${PGR_DB_NAME:-pgr_teste}" "$@"; }
{
 date -u +%FT%TZ
 git rev-parse HEAD
 git branch --show-current
 git rev-parse baseline-legado
 git diff --stat baseline-legado HEAD -- sql legado docker-compose.yml
 uname -smr
 nproc
 free -m
 docker version --format '{{.Server.Version}}'
 docker compose version
 docker inspect --format 'image={{.Image}} configured_image={{.Config.Image}} cpus={{.HostConfig.NanoCpus}} memory={{.HostConfig.Memory}} shm={{.HostConfig.ShmSize}}' pgr-postgres
 docker stats --no-stream pgr-postgres
 docker compose exec -T pgr-postgres pg_isready -U "${PGR_DB_USER:-pgr_dev}" -d "${PGR_DB_NAME:-pgr_teste}"
 sha256sum sql/schema.sql sql/dados/*.csv
} > "$OUT/ambiente.log" 2>&1
db < "$DIR/inventario.sql" > "$OUT/inventario.log" 2>&1
python3 - "$DIR/consultas.sql" "$OUT" <<'PY'
import sys, pathlib, re, subprocess
src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
import os
cmd=['docker','compose','exec','-T','pgr-postgres','psql','-X','-qAt','-v','ON_ERROR_STOP=1','-U',os.getenv('PGR_DB_USER','pgr_dev'),'-d',os.getenv('PGR_DB_NAME','pgr_teste')]
queries=[]
for line in src.read_text().splitlines():
    if line.startswith('-- Q'): label=line.split()[1]
    if line.startswith('SELECT'): queries.append((label,line))
import json,csv,statistics
with (out/'medicoes.csv').open('w') as f:
    w=csv.writer(f); w.writerow(['consulta','repeticao','planning_ms','execution_ms','shared_hit','shared_read','rows','node'])
    for label,q in queries:
        for run in range(1,7):
            statement='BEGIN READ ONLY; EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) '+q+' ROLLBACK;'
            p=subprocess.run(cmd,input=statement,text=True,capture_output=True)
            (out/f'{label}-{run}.stderr.log').write_text(p.stderr)
            p.check_returncode()
            (out/f'{label}-{run}.json').write_text(p.stdout)
            plan=json.loads(p.stdout)[0]; root=plan['Plan']
            w.writerow([label,run,plan['Planning Time'],plan['Execution Time'],root.get('Shared Hit Blocks',0),root.get('Shared Read Blocks',0),root['Actual Rows'],root['Node Type']])
        print(label, '6 planos coletados',flush=True)
PY
docker stats --no-stream pgr-postgres > "$OUT/carga-final.log"
db -c 'SELECT relname,n_live_tup,n_dead_tup,last_analyze,last_autoanalyze FROM pg_stat_user_tables ORDER BY relname;' -c "SELECT count(*) AS outras_sessoes_ativas FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid() AND state='active';" > "$OUT/estatisticas-final.log"
python3 "$DIR/resumir.py" "$OUT"
