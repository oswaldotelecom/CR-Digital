#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
command -v node >/dev/null || { echo 'Erro: Node não encontrado' >&2; exit 1; }
exec node "$ROOT/scripts/inicializar-postgres.js"
