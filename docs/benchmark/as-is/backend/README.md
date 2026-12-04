# AS-IS backend — Issue #2

**Responsável:** Serjão · **Destinatários:** Clarinha e Tech Lead · **Data:** 04/12/2026  
**Status:** benchmark concluído; refatoração não iniciada, aguardando aprovação.

## Referência e condições

- Branch de trabalho: `serjao/issue-2-as-is`, criada a partir de `develop`.
- Commit de referência (develop): `6a617ef11ca85ce3202e519338b6000863130699`.
- Tag `baseline-legado`: `42540047c640d51b40fd97557a9b8c01249ab1ec`; código, SQL, scripts de carga e Compose idênticos ao commit de referência.
- Cloud Linux x86_64, Intel Xeon Platinum 8573C: 5 CPUs visíveis, quota de 4 CPUs (cgroup), 32 GiB de limite de memória, sem swap. API no host, PostgreSQL 16.16 via Docker, loopback, porta 55432, API 3300. Docker 29.9.2, Compose 2.40.3, SDK 10.0.404 compilando alvo net8.0, runtime 8.0.34, Npgsql 8.0.6. Build Release sem warnings ou erros.
- Massa CSV original versionada, carregada no onboarding e preservada. Contagens e hashes dos arquivos fonte registrados. 20.000 reuniões, 120.000 pilares de reunião, 80.000 presenças, 64.000 medições, 64.000 metas, 12.000 snapshots, 8.000 PIAPS, 18.000 planos, 13.223 escalonamentos, 25.000 comentários, 180 pessoas, 12 plantas, 6 pilares, 4 indicadores.
- Processo da API recém-iniciado; uma verificação de prontidão anterior. Banco e volume já existentes, sem flush de cache. Três aquecimentos por rota e 30 repetições medidas, na ordem da tabela, um cliente sequencial, sem pausas nem concorrência; GET sem filtros opcionais, planta 1 e reunião 1. Total: 198 chamadas (180 medidas + 18 aquecimento), além da verificação de prontidão e 6 capturas posteriores.
- Coleta em UTC (horário local de Brasília: UTC-3); timestamps individuais nos CSVs. Sem alterações de índices, tuning ou código.

## Resultados medidos

p50 e p95: percentil nearest-rank das chamadas válidas, medido no cliente desde a abertura da conexão HTTP até leitura integral da resposta. SQL: contador reportado pela API; no health, diferença entre contadores acumulados de chamadas consecutivas (sem concorrência). CPU: delta de tempo de CPU do processo / tempo de parede, 100% equivale a um núcleo. RSS: memória residente do processo, pico amostrado a cada ~100 ms e nos limites da fase.

| GET | HTTP 200 / medidos | p50 (ms) | p95 (ms) | SQL/request | CPU API (% núcleo) | RSS pico (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| /health | 30/30 | 8,23 | 11,87 | 1 | 46,65 | 44,30 |
| /api/reunioes | 30/30 | 491,60 | 566,87 | 61 | 38,18 | 125,30 |
| /api/dashboard/1 | 30/30 | 808,95 | 939,51 | 96 | 29,14 | 193,06 |
| /api/piaps | 30/30 | 413,87 | 908,23 | 45 | 25,03 | 193,19 |
| /api/escalonamentos | 30/30 | 159,93 | 221,80 | 20 | 29,20 | 193,31 |
| /api/reunioes/1/resumo | 30/30 | 234,68 | 302,48 | 28 | 29,13 | 195,69 |

**180/180 HTTP 200, zero falhas de transporte ou das verificações de estrutura JSON.** Total de 7.530 consultas SQL nas chamadas medidas, segundo contadores do legado. Os 18 aquecimentos também foram bem-sucedidos. Maior latência individual: PIAPS, 1.335,80 ms. O RSS cresceu durante a sequência; a observação isolada não comprova vazamento de memória.

### PostgreSQL (docker stats)

Amostras de CPU e memória do contêiner que começaram e terminaram durante a mesma fase medida, excluindo transições. CPU em percentual de um núcleo; memória segundo Docker (não RSS do processo). Cada amostragem demora aproximadamente 2 s.

| Rota | Amostras | CPU média (%) | CPU pico (%) | Memória pico (MiB) |
|---|---:|---:|---:|---:|
| health | 0 | N/D | N/D | N/D |
| reuniões | 7 | 157,70 | 167,41 | 416,4 |
| dashboard | 11 | 154,48 | 163,91 | 416,1 |
| PIAPS | 6 | 157,34 | 182,63 | 410,6 |
| escalonamentos | 1 | 166,74 | 166,74 | 420,2 |
| resumo | 2 | 164,31 | 178,18 | 429,1 |

O health terminou em 0,257 s, menor que a janela de amostragem Docker; não há amostra isolada para ele. As amostras de escalonamentos e resumo são escassas. Não confundir CPU da API com CPU do contêiner nem comparar RSS como memória exclusiva de cada requisição.

## Gargalos observados

1. **N+1 e criação repetida de conexões**: listagem de reuniões executa 61 consultas para 12 itens; dashboard 96 para 10 snapshots; PIAPS 45 para 12 itens. `legado/Program.cs:81` desativa pooling e os helpers abrem uma nova conexão com Npgsql para cada consulta (Gerenciador:40; Motor:50; Processador:39). Loops em Gerenciador:183–330 e Motor:181–289 fazem leituras adicionais por item. A combinação aumenta round-trips e custo de abertura, sem atribuir percentual causal sem profiling.
2. **Varreduras repetitivas**: EXPLAIN ANALYZE BUFFERS, executado após a coleta HTTP, confirmou Seq Scan em PIAP (8.000 linhas descartadas, 2,438 ms), plano_acao (18.000, 2,925 ms), meta_indicador (9.388 descartadas até LIMIT 1, 0,700 ms), dashboard_snapshot (11.006 descartadas e sort top-N, 1,754 ms). Presença usou índice PK (0,155 ms). Evidência em query-plans.log; não são tempos de toda a requisição, nem testes com cache frio.
3. **Variabilidade de latência:** PIAPS p95 908,23 ms contra p50 413,87 ms; dashboard é o maior p50 e p95. O teste não determina causalidade da cauda de distribuição.
4. **Contrato:** parâmetros adicionais (turno, dias, status, top3, nivelOrigem, nivelDestino) existem no legado; dias limita snapshots, não intervalo temporal. A meta descrita no resumo não está no JSON. Listagens limitadas sem paginação. Comunicar à Clarinha e alinhar com Dudu antes do TO-BE. Cleitinho deve avaliar planos e índices em issue própria.

## Reprodução

Executar a partir da raiz do repositório, em ambiente isolado, com Docker Compose, Python 3, SDK .NET 8 ou 10 e runtime .NET 8 disponíveis. Em Cloud, ativar SDK local se necessário (`export PATH=/workspace/.cr-digital-tools/dotnet:$PATH DOTNET_ROOT=/workspace/.cr-digital-tools/dotnet`). Não usar banco compartilhado ou de produção.

```bash
B=docs/benchmark/as-is/backend
bash "$B/start-db.sh"           # carga inicial atômica dos CSVs se esquema ausente; não trunca
# conferir contagens e hashes do dataset antes de medir
sha256sum -c "$B/dataset-sha256.txt"
ARTIFACTS=/tmp/cr-benchmark-artifacts
dotnet build legado/Legado.csproj -c Release --artifacts-path "$ARTIFACTS"
# usar diretório novo para não sobrescrever evidências desta coleta
RUN=/tmp/cr-benchmark-run-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$RUN"
PORT=3300 dotnet "$ARTIFACTS/bin/Legado/release/Legado.dll" > "$RUN/api.log" 2>&1 &
API_PID=$!
# aguardar prontidão; somente uma chamada bem-sucedida antes de medir
curl -fsS --retry 10 --retry-connrefused http://127.0.0.1:3300/health
set -o pipefail
python "$B/benchmark.py" --pid "$API_PID" --out "$RUN" --warmup 3 --repeat 30 | tee "$RUN/benchmark.log"
# opcional: reprodução dos prints requer Python Playwright e Chromium instalados
PYTHONDONTWRITEBYTECODE=1 python "$B/capture_prints.py" --out "$RUN" | tee "$RUN/prints.log"
docker compose exec -T pgr-postgres psql -U pgr_dev -d pgr_teste -v ON_ERROR_STOP=1 < "$B/query-plans.sql" > "$RUN/query-plans.log"
kill "$API_PID"
```

Para comparação TO-BE, preservar massa, build Release, runtime adequado, limite de CPU e RAM, URL/rotas, parâmetros, ordem, aquecimento e número de repetições. Iniciar processo novo. Excluir capturas e EXPLAIN da janela HTTP. Adaptar somente a instrumentação SQL se o novo contrato não expuser contador; documentar método equivalente de contagem. Não inferir capacidade sob concorrência a partir deste benchmark sequencial.

## Evidências e limitações

- `environment.txt`, `dataset-counts.txt`, `dataset-sha256.txt`: ambiente, massa e referência.
- `build.log`, `database-start.log`, `api.log`, `benchmark.log`, `prints.log`: logs reais.
- `requests.csv`, `summary.csv`: amostras e resultados; `responses.jsonl`: respostas de todas as chamadas; `responses/*.json`: primeiro retorno medido de cada rota.
- `resources-api.csv`, `resources-db.csv`: amostragem temporal de CPU e memória.
- `prints/*.png`: capturas reais de Chromium headless, realizadas depois das medições (não representam a mesma chamada medida).
- `query-plans.{sql,log}`: consultas representativas e planos reais.
- `benchmark.py`, `capture_prints.py`, `start-db.sh`: scripts reutilizáveis. O benchmark valida HTTP e estrutura mínima, não substitui uma suíte de testes de domínio.

Limitações: uma execução neste hardware virtualizado; cache quente/compartilhado, nenhum teste cold-cache, concorrente, endurance, comparação TO-BE ou profiling de alocações. Contador SQL instrumentado pelo próprio legado, não contador independente do servidor. Massa identificada por hashes dos CSVs e contagens, não por checksum de todas as linhas persistidas. Não há suite automatizada legada. Nenhuma dessas limitações impediu a execução do escopo AS-IS; não iniciar implementação sem aprovação do Tech Lead.
