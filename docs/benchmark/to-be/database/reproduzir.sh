#!/usr/bin/env bash
# Execute em ambiente exclusivo, sem outras cargas; não modifica pgr_teste.
# O clone tem nome fixo propositalmente. Falha se já existir; não exclui dados.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
cd "$(git -C "$D" rev-parse --show-toplevel)"
OUT="${1:?Informe novo diretório de evidências (fora do AS-IS)}"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
export PGR_DB_NAME=pgr_issue3_bench
docker compose exec -T pgr-postgres psql -X -v ON_ERROR_STOP=1 -U pgr_dev -d postgres -c 'CREATE DATABASE pgr_issue3_bench TEMPLATE pgr_teste;' > "$OUT/clone.log"
# Se necessário, configurar PATH e DOTNET_ROOT previamente.
ARTIFACTS="$(mktemp -d)"
dotnet build legado/Legado.csproj -c Release --artifacts-path "$ARTIFACTS" > "$OUT/build.log"
export LEGADO_DLL="$ARTIFACTS/bin/Legado/release/Legado.dll"
bash docs/benchmark/as-is/database/benchmark.sh "$OUT/sql-controle"
"$D/benchmark-http.sh" "$OUT/controle-http"
"$D/validar-migration.sh" "$OUT/integridade"
bash docs/benchmark/as-is/database/benchmark.sh "$OUT/sql-otimizado"
"$D/benchmark-http.sh" "$OUT/otimizado-http"
python3 "$D/comparar.py" "$OUT"
