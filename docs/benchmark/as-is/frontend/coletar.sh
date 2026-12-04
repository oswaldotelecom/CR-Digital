#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
d=docs/benchmark/as-is/frontend
base="${BASE_URL:-http://localhost:3300}"
mkdir -p "$d"
{
 date -u '+UTC %FT%TZ'
 git rev-parse HEAD
 git rev-parse baseline-legado
 git branch --show-current
 echo 'Arquivos versionados no baseline:'
 git ls-tree -r --name-only baseline-legado
 echo 'Diferenças em legado, SQL e scripts:'
 git diff --stat baseline-legado HEAD -- legado sql scripts
 echo 'Rotas, métodos, limites, formato:'
 git grep -nE 'LimitePadrao|QueryString|ContentType|metodo !=|caminho ==|caminho.StartsWith' baseline-legado -- legado/Program.cs
} > "$d/inventario.txt"
{
 date -u '+UTC %FT%TZ'
 uname -smr
 grep PRETTY_NAME /etc/os-release
 nproc
 free -h
 cat /sys/fs/cgroup/cpu.max /sys/fs/cgroup/memory.max
 "${DOTNET:-dotnet}" --list-sdks
 "${DOTNET:-dotnet}" --list-runtimes
 docker version --format '{{.Server.Version}}'
 docker compose exec -T pgr-postgres psql -U pgr_dev -d pgr_teste -Atc 'SHOW server_version; SHOW shared_buffers; SHOW effective_cache_size;'
 echo 'Linhas por tabela (base em execução):'
 for t in planta pessoa pilar reuniao reuniao_usuario reuniao_pilar indicador indicador_valor meta_indicador plano_acao piap escalonamento comentario dashboard_snapshot; do
  docker compose exec -T pgr-postgres psql -U pgr_dev -d pgr_teste -Atc "SELECT '$t',count(*) FROM $t"
 done
 echo 'SHA256 dos CSV originais:'
 sha256sum sql/dados/*.csv
} > "$d/ambiente.txt"
# Somente consultas normais; logs contêm metadados e contagens, não payloads de pessoas.
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
{
 echo 'Método: GET, sequencial, uma requisição por caso, timeout 120s. Sem limpeza de cache.'
 for route in / /health /api/reunioes '/api/reunioes?plantaId=1&nivel=N1' '/api/reunioes?plantaId=999999' /api/dashboard/1 /api/piaps /api/escalonamentos /api/reunioes/1/resumo /api/reunioes/999999999/resumo; do
  echo "GET $route"
  if curl -sS --max-time 120 -o "$tmp" -w 'HTTP=%{http_code} content_type=%{content_type} bytes=%{size_download} segundos=%{time_total}\n' "$base$route"; then
   python3 - "$tmp" <<'PY'
import json,sys
try:
 d=json.load(open(sys.argv[1]))
 print('chaves:', ', '.join(d))
 for k,v in d.items():
  if isinstance(v,list): print(k, 'quantidade=',len(v))
  elif k in ('status','erro','total','tempo_ms','consultas_sql'): print(k, '=',v)
except (ValueError,TypeError): print('Resposta não JSON')
PY
  else echo 'Falha de transporte'; fi
 done
} > "$d/http.txt"
