#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
cd "$(git -C "$D" rev-parse --show-toplevel)"
: "${PGR_DB_NAME:?Informe o banco isolado pgr_issue3_bench}"
[[ "$PGR_DB_NAME" == pgr_issue3_bench ]] || { echo "Banco não autorizado para teste"; exit 1; }
OUT="${1:-$D/integridade}"
mkdir -p "$OUT"
db(){ docker compose exec -T pgr-postgres psql -X -v ON_ERROR_STOP=1 -U pgr_dev -d "$PGR_DB_NAME" "$@"; }
snapshot(){ db -qAt -f /dev/stdin < "$D/integridade.sql" > "$OUT/$1-dados.txt"; db -qAt -f /dev/stdin < "$D/indices.sql" > "$OUT/$1-indices.txt"; }
snapshot antes
db < sql/migrations/003_20261204_indice_performance.up.sql > "$OUT/up.log"
snapshot aplicado
cmp "$OUT/antes-dados.txt" "$OUT/aplicado-dados.txt"
db < sql/migrations/003_20261204_indice_performance.down.sql > "$OUT/down.log"
snapshot revertido
cmp "$OUT/antes-dados.txt" "$OUT/revertido-dados.txt"
cmp "$OUT/antes-indices.txt" "$OUT/revertido-indices.txt"
db < sql/migrations/003_20261204_indice_performance.up.sql > "$OUT/reup.log"
snapshot reaplicado
cmp "$OUT/antes-dados.txt" "$OUT/reaplicado-dados.txt"
cmp "$OUT/aplicado-indices.txt" "$OUT/reaplicado-indices.txt"
echo 'OK: dados, colunas e constraints idênticos; rollback restaurou índices originais; reaplicação reproduziu índices.'
