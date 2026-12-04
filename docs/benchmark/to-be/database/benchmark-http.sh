#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
cd "$(git -C "$D" rev-parse --show-toplevel)"
: "${PGR_DB_NAME:?Informe banco isolado}"
[[ "$PGR_DB_NAME" == pgr_issue3_bench ]] || exit 1
: "${LEGADO_DLL:?Informe DLL Release do legado}"
OUT="${1:?Informe diretório novo de evidências}"
mkdir -p "$OUT"
PORT=3300 dotnet "$LEGADO_DLL" > "$OUT/api.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
curl -fsS --retry 15 --retry-connrefused --retry-delay 1 http://127.0.0.1:3300/health > "$OUT/health-ready.json"
python3 docs/benchmark/as-is/backend/benchmark.py --pid "$pid" --out "$OUT" --warmup 3 --repeat 30 > "$OUT/benchmark.log" 2>&1
