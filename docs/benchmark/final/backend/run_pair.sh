#!/usr/bin/env bash
# Não executar antes de autorização explícita do Tech Lead.
set -euo pipefail
if [[ ${1:-} != --execute-approved || $# != 3 ]]; then
  echo "Uso (somente após aprovação): $0 --execute-approved backend-control|integrated NOVO_DIRETORIO" >&2; exit 2
fi
profile=$2
[[ "$profile" == backend-control || "$profile" == integrated ]] || exit 2
out=$(realpath -m "$3"); [[ ! -e "$out" ]] || { echo "Diretório já existe" >&2; exit 2; }
root=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
cd "$root"
script=docs/benchmark/final/backend
: "${LEGACY_DLL:?Informe DLL Release legado já compilada}"
: "${TOBE_DLL:?Informe DLL Release TO-BE já compilada}"
: "${LEGACY_COMMIT:?Informe SHA do código legado compilado}"
: "${TOBE_COMMIT:?Informe SHA do código TO-BE compilado}"
[[ -f "$LEGACY_DLL" && -f "$TOBE_DLL" ]]
old_db=${CR_BENCH_ORIGINAL_DB:-pgr_teste}
new_db=$old_db
if [[ "$profile" == integrated ]]; then new_db=${CR_BENCH_OPTIMIZED_DB:-pgr_docker_integration}; [[ "$old_db" != "$new_db" ]]; fi
[[ "$old_db" =~ ^[a-zA-Z0-9_]+$ && "$new_db" =~ ^[a-zA-Z0-9_]+$ ]]
# Evita consultas externas ou DB divergente. O script usa exclusivamente o PostgreSQL local.
export PGR_DB_HOST=127.0.0.1 PGR_DB_PORT=55432 PGR_DB_USER=${PGR_DB_USER:-pgr_dev}
export PGR_DB_PASSWORD=${PGR_DB_PASSWORD:-pgr_dev_password}
export ASPNETCORE_URLS=http://127.0.0.1:3300 PORT=3300
mkdir -p "$out"
{
  date -u +%FT%TZ; git rev-parse HEAD; uname -srmo; lscpu; nproc
  cat /sys/fs/cgroup/cpu.max /sys/fs/cgroup/memory.max
  free -h; python --version; dotnet --list-sdks; dotnet --list-runtimes
  docker version --format '{{.ServerVersion}}'
  docker inspect pgr-postgres --format 'image={{.Image}} memory={{.HostConfig.Memory}} nano_cpus={{.HostConfig.NanoCpus}}'
  printf 'legacy_commit=%s\ntobe_commit=%s\nprofile=%s\n' "$LEGACY_COMMIT" "$TOBE_COMMIT" "$profile"
  sha256sum "$LEGACY_DLL" "$TOBE_DLL"
} > "$out/environment.txt"
sha256sum -c docs/benchmark/as-is/backend/dataset-sha256.txt > "$out/csv-check.log"
# Consulta versionada por Cleitinho: somente leitura, não cria índices nem altera dados.
inventory() {
    local db=$1 dest=$2
    docker exec -i pgr-postgres psql -X -A -t -v ON_ERROR_STOP=1 -U "$PGR_DB_USER" -d "$db" < docs/benchmark/to-be/database/integridade.sql > "$dest-integrity.txt"
    docker exec -i pgr-postgres psql -X -A -t -v ON_ERROR_STOP=1 -U "$PGR_DB_USER" -d "$db" -c "select indexname,indexdef from pg_indexes where schemaname='public' order by indexname" > "$dest-indexes.txt"
}
inventory "$old_db" "$out/asis-before"
inventory "$new_db" "$out/tobe-before"
diff -u "$out/asis-before-integrity.txt" "$out/tobe-before-integrity.txt"
cmp docs/integracao/docker/backend/integrity-pgr_teste.txt "$out/asis-before-integrity.txt"
[[ $(wc -l < "$out/asis-before-indexes.txt") == 15 ]]
cmp docs/integracao/docker/backend/original-indexes-before.txt "$out/asis-before-indexes.txt"
if [[ "$profile" == integrated ]]; then
  [[ $(wc -l < "$out/tobe-before-indexes.txt") == 23 ]]
  cmp docs/integracao/docker/backend/optimized-indexes.txt "$out/tobe-before-indexes.txt"
else
  cmp "$out/asis-before-indexes.txt" "$out/tobe-before-indexes.txt"
fi
docker exec -i pgr-postgres psql -X -A -t -U "$PGR_DB_USER" -d "$old_db" -c 'select version(); show shared_buffers; show max_connections; show work_mem;' > "$out/db-settings.txt"
pid=
cleanup() { if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi; }
trap cleanup EXIT
run_one() {
  local version=$1 round=$2 concurrency=$3 dll db dir
  if [[ "$version" == as-is ]]; then dll=$LEGACY_DLL; db=$old_db; else dll=$TOBE_DLL; db=$new_db; fi
  dir="$out/round-${round}-c${concurrency}-${version}"
  # Never kill an existing listener; demand an exclusive machine/port.
  if ss -H -ltn 'sport = :3300' | grep -q .; then echo "Porta 3300 ocupada" >&2; exit 1; fi
  PGR_DB_NAME="$db" dotnet "$dll" > "$dir-api.log" 2>&1 & pid=$!
  local ready=false
  for _ in {1..30}; do
    if curl -fsS --max-time 3 http://127.0.0.1:3300/health > "$dir-health.json"; then
      python - "$dir-health.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1])); assert x['status']=='ok' and x['banco']=='postgres' and x['servico']=='cr-digital-legado'
PY
      ready=true; break
    fi
    kill -0 "$pid"; sleep 1
  done
  [[ "$ready" == true ]]
  PYTHONDONTWRITEBYTECODE=1 python "$script/collect.py" --execute-approved --pid "$pid" --out "$dir" \
    --version "$version" --profile "$profile" --round "$round" --concurrency "$concurrency" --warmup 12 --repeat 200 | tee "$dir.log"
  cleanup;pid=
}
# Ordem pareada alternada; o bloco c=1 precede c=4 em ambas as versões.
for c in 1 4; do
    for round in 1 2 3; do
        if (( round % 2 )); then versions=(as-is to-be); else versions=(to-be as-is); fi
        for version in "${versions[@]}"; do run_one "$version" "$round" "$c"; done
    done
done
inventory "$old_db" "$out/asis-after"
inventory "$new_db" "$out/tobe-after"
for label in asis tobe; do
  cmp "$out/$label-before-integrity.txt" "$out/$label-after-integrity.txt"
  cmp "$out/$label-before-indexes.txt" "$out/$label-after-indexes.txt"
done
touch "$out/complete"
PYTHONDONTWRITEBYTECODE=1 python "$script/compare.py" "$out"
