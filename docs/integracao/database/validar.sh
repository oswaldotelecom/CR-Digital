#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$(git -C "$DIR" rev-parse --show-toplevel)"
OUT="${1:?Informe um novo diretório de evidências}"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
export COMPOSE_PROJECT_NAME=cr-digital-db-integracao-final
export PGR_COMPOSE_OVERRIDE="$DIR/compose.isolado.yml"
dc(){ docker compose -f docker-compose.yml -f "$PGR_COMPOSE_OVERRIDE" "$@"; }
db(){ dc exec -T pgr-postgres psql -X -qAt -v ON_ERROR_STOP=1 -U pgr_dev -d pgr_teste "$@"; }
snap(){
 db < docs/benchmark/to-be/database/integridade.sql > "$OUT/$1-dados.txt"
 db < docs/benchmark/to-be/database/indices.sql > "$OUT/$1-indices.txt"
}
dc config --quiet
bash scripts/carga.sh > "$OUT/carga-inicial.log" 2>&1
snap inicial
cmp docs/benchmark/to-be/database/integridade/antes-dados.txt "$OUT/inicial-dados.txt"
[[ "$(wc -l < "$OUT/inicial-indices.txt")" -eq 23 ]]
bash scripts/carga.sh > "$OUT/reaplicacao.log" 2>&1
snap reaplicado
cmp "$OUT/inicial-dados.txt" "$OUT/reaplicado-dados.txt"
cmp "$OUT/inicial-indices.txt" "$OUT/reaplicado-indices.txt"
dc restart pgr-postgres > "$OUT/restart.log" 2>&1
dc up -d --wait --wait-timeout 120 pgr-postgres >> "$OUT/restart.log" 2>&1
snap reiniciado
cmp "$OUT/inicial-dados.txt" "$OUT/reiniciado-dados.txt"
cmp "$OUT/inicial-indices.txt" "$OUT/reiniciado-indices.txt"
dc ps > "$OUT/compose-ps.log"
dc exec -T pgr-postgres pg_isready -h 127.0.0.1 -U pgr_dev -d pgr_teste > "$OUT/health.log"
docker inspect --format '{{.State.Health.Status}}' pgr-postgres-integracao-final >> "$OUT/health.log"
docker inspect --format '{{range .Mounts}}{{.Type}} {{.Name}} {{.Destination}}{{println}}{{end}}' pgr-postgres-integracao-final > "$OUT/volume.log"
PGPASSWORD="$(dc exec -T pgr-postgres printenv POSTGRES_PASSWORD)" docker run --rm --network "${COMPOSE_PROJECT_NAME}_default" -e PGPASSWORD postgres:16-alpine psql -X -v ON_ERROR_STOP=1 -h pgr-postgres -p 5432 -U pgr_dev -d pgr_teste -c 'SELECT current_database(),current_user,version();' -c "SELECT count(*) AS indices FROM pg_indexes WHERE schemaname='public';" > "$OUT/conexao-interna.log" 2>&1
dc logs --no-color pgr-postgres > "$OUT/postgres.log"
echo "OK: massa, índices, reinício e conexão interna validados."
