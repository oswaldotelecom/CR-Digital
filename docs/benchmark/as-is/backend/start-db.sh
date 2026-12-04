#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
export PGR_DB_PORT=55432
docker compose up -d pgr-postgres
db() { docker compose exec -T pgr-postgres psql -v ON_ERROR_STOP=1 -U pgr_dev -d pgr_teste "$@"; }
for i in {1..40}; do
  if docker compose exec -T pgr-postgres pg_isready -U pgr_dev -d pgr_teste >/dev/null 2>&1; then break; fi
  sleep 2
done
docker compose exec -T pgr-postgres pg_isready -U pgr_dev -d pgr_teste
if [[ "$(db -Atc "SELECT to_regclass('public.reuniao') IS NOT NULL")" == f ]]; then
  # Atomic initial load using committed CSV files, not the generator or TRUNCATE.
  {
    echo 'BEGIN;'
    cat sql/schema.sql
    for spec in 'planta:id,nome,codigo,ativa' 'pessoa:id,nome,email,cargo,planta_id' 'pilar:id,descricao,ordem' 'indicador:id,nome,unidade,meta,limite_verde,limite_amarelo' 'reuniao:id,planta_id,nivel,data_reuniao,dia_semana,inicio,fim,status,campo_timer_segundos,resumo_texto' 'reuniao_usuario:reuniao_id,pessoa_id,presente,papel' 'reuniao_pilar:reuniao_id,pilar_id,timer_segundos,observacao' 'indicador_valor:id,planta_id,reuniao_id,indicador_id,periodo,real,acumulado,override_valor,origem,payload' 'meta_indicador:id,planta_id,indicador_id,periodo,valor,tipo_periodo' 'dashboard_snapshot:id,planta_id,periodo,delay,speed_loss,waste,oee,kpi_json,recalculado' 'plano_acao:id,reuniao_id,planta_id,dono_id,descricao,prazo,status,semaforo,concluido' 'piap:id,planta_id,reuniao_id,criado_por,problema,impacto,acao_imediata,top3,go_and_see,suporte_solicitado,status,criado_em' 'escalonamento:id,piap_id,nivel_origem,nivel_destino,campo_escalonado_id,motivo,criado_em' 'comentario:id,entidade_tipo,entidade_id,pessoa_id,texto,criado_em'; do
      table=${spec%%:*}; cols=${spec#*:}
      echo "COPY $table($cols) FROM STDIN WITH (FORMAT csv, HEADER true, NULL '');"
      cat "sql/dados/$table.csv"
      printf '\\.\n'
    done
    echo 'COMMIT;'
  } | db
fi
db -Atc 'SELECT count(*) FROM planta; SELECT count(*) FROM reuniao; SELECT count(*) FROM indicador_valor;'
