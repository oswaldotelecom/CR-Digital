# TO-BE Backend — Issue #2 | Relatório técnico

**Responsável:** Serjão · **Revisão:** Clarinha e Tech Lead · 04/12/2026

Implementação completa dos seis endpoints em ASP.NET Core .NET 10. Baseline aprovada: [AS-IS backend](../../as-is/backend/README.md). Código executado: commit `824a37e` (branch exclusiva `serjao/issue-2-to-be`, base `fe42e9a19eac385fc1cd9ebb97ef388da9cacb22`). Baseline original: `42540047c640d51b40fd97557a9b8c01249ab1ec`. Nenhum arquivo legado, SQL original ou evidência AS-IS alterado.

## Condições e critérios

- Mesmo ambiente Cloud Linux x86_64, Xeon Platinum 8573C, 5 CPUs visíveis com quota de 4, limite 32 GiB de RAM, mesma instância PostgreSQL 16.16, imagem `postgres:16-alpine` com mesmo ID.
- .NET SDK 10.0.404, runtime ASP.NET Core/.NET 10.0.15, Npgsql 8.0.6, Release. AS-IS: net8.0, runtime 8.0.34; stack modernizada é parte da intervenção.
- Mesmas contagens das 14 tabelas e hashes SHA-256 verificados dos CSVs. Não regenerados. Apenas índices originais (15, PKs e unicidade de planta); inventário antes/depois idêntico. Nenhuma migration ou índice de Cleitinho aplicado.
- Processo novo, uma chamada de prontidão, porta 3300, loopback, cache quente sem reinicialização, três aquecimentos e 30 medições por rota, mesma ordem e URL do script AS-IS inalterado. Cliente único sequencial; nenhum teste ou Docker build simultâneo. Não se compara cold-start. PostgreSQL já havia sido utilizado nos testes; não há garantia do mesmo estado exato de cache.
- Medição de p50/p95 nearest-rank, latência de cliente inclusive leitura do corpo, CPU de processo pelo /proc, RSS amostrada e nos limites da fase. SQL por contador da API, delta do cumulativo no health, sem concorrência.
- Datas e timestamps de domínio preservados; somente `tempo_ms`, `consultas_sql`, `ultimaRequisicaoEm` e `consultasAcumuladas` removidos do primeiro nível na comparação.

## Resultado principal

Cada rota obteve 30/30 HTTP 200 nas duas versões. 180/180 medidos e 18/18 aquecimentos no TO-BE.

| GET | p50 AS-IS → TO-BE ms | redução | p95 AS-IS → TO-BE ms | redução | SQL AS-IS → TO-BE | redução |
|---|---:|---:|---:|---:|---:|---:|
| /health | 8,23 → 1,18 | 85,64% | 11,87 → 4,52 | 61,91% | 1 → 1 | 0% |
| /api/reunioes | 491,60 → 7,43 | 98,49% | 566,87 → 8,60 | 98,48% | 61 → 1 | 98,36% |
| /api/dashboard/1 | 808,95 → 12,75 | 98,42% | 939,51 → 21,72 | 97,69% | 96 → 3 | 96,88% |
| /api/piaps | 413,87 → 6,28 | 98,48% | 908,23 → 17,10 | 98,12% | 45 → 1 | 97,78% |
| /api/escalonamentos | 159,93 → 2,39 | 98,50% | 221,80 → 2,67 | 98,80% | 20 → 1 | 95,00% |
| /api/reunioes/1/resumo | 234,68 → 12,60 | 94,63% | 302,48 → 15,31 | 94,94% | 28 → 7 | 75,00% |

Consultas SQL: **7.530 → 420 (-94,42%)** nas 180 chamadas medidas. Redução de p95 em todas as rotas, sem regressão funcional detectada. Resultados percentuais calculados sobre valores não arredondados de summary.csv; `comparison.csv` contém também taxa de sucesso e throughput.

### CPU e memória da API

| Rota | CPU total (s) AS-IS → TO-BE | redução | CPU média (% de núcleo) AS-IS → TO-BE | pico RSS (MiB) AS-IS → TO-BE | redução |
|---|---:|---:|---:|---:|---:|
| health | 0,12 → 0,05 | 58,33% | 46,65 → 105,56 | 44,30 → 60,17 | -35,82% |
| reuniões | 5,77 → 0,06 | 98,96% | 38,18 → 24,74 | 125,30 → 62,05 | 50,48% |
| dashboard | 7,29 → 0,20 | 97,26% | 29,14 → 45,65 | 193,06 → 65,92 | 65,86% |
| PIAPS | 3,76 → 0,12 | 96,81% | 25,03 → 49,54 | 193,19 → 66,55 | 65,55% |
| escalonamentos | 1,48 → 0,05 | 96,62% | 29,20 → 64,59 | 193,31 → 66,55 | 65,57% |
| resumo | 2,14 → 0,31 | 85,51% | 29,13 → 78,99 | 195,69 → 67,80 | 65,35% |

CPU total da API nas fases medidas: **20,56 → 0,79 s (-96,16%)**. CPU percentual aumentou em cinco rotas, porque o tempo de parede caiu mais que o CPU consumido; 100% representa um núcleo, não toda a máquina. Fases TO-BE muito curtas, resolução de ticks do /proc e amostragem RSS limitam precisão. RSS inicial health +35,82% (maior custo fixo ASP.NET Core); pico ao final da sequência caiu 65,35%. Não interpretar RSS como alocação exclusiva de uma requisição ou prova de vazamento.

### PostgreSQL — rodada suplementar

O monitor Docker original requer janela de aproximadamente 2 s e todas as fases TO-BE duraram menos que isso; nenhuma amostra de fase isolada, não extrapolamos. Para obter comparação real de CPU do banco, executamos depois uma rodada adicional, com 3 aquecimentos e 30 chamadas por rota por versão, contador cumulativo de CPU do Docker (ns) e memória nos limites de fase (usage menos inactive_file). Legado porta 3301, TO-BE 3300, mesma instância, um serviço chamado por vez. Não substitui a coleta principal.

| Rota | CPU DB (s) AS-IS → TO-BE | redução | memória DB final (MiB) AS-IS → TO-BE |
|---|---:|---:|---:|
| health | 0,376 → 0,059 | 84,39% | 367,76 → 522,00 |
| reuniões | 24,669 → 0,508 | 97,94% | 449,86 → 526,20 |
| dashboard | 35,498 → 0,466 | 98,69% | 519,89 → 526,31 |
| PIAPS | 17,341 → 0,276 | 98,41% | 520,29 → 526,85 |
| escalonamentos | 6,949 → 0,211 | 96,96% | 520,84 → 526,86 |
| resumo | 10,088 → 0,548 | 94,57% | 522,30 → 527,03 |

Total DB CPU: **94,92 → 2,07 s (-97,82%)**. Memória do DB ao final aumentou 0,91% (522,30 → 527,03 MiB); TO-BE iniciou após aquecimento do legado e o cache não foi limpo, portanto não se atribui a diferença à versão da API. Contadores abrangem todo contêiner inclusive atividade de fundo e pequena sobrecarga de coleta. Não reportamos pico de DB da rodada suplementar: somente limites de fase medidos. Arquivos `db-resources-supplement.csv/log` são evidências brutas.

## Qualidade e equivalência

- Build Release da solução: zero erros e avisos; dotnet publish concluído.
- 42 testes unitários + 13 de integração: **55/55 aprovados**. Testes de parâmetros, casos de erro, semáforo, parsing numérico e consultas reais.
- Regressão HTTP estrita: **39/39** (6 fixtures da AS-IS, 33 chamadas ao legado em execução e TO-BE, incluindo filtros e erros 400/404). 
- Equivalência entre as execuções completas de benchmark: **198/198** pares iguais incluindo campos e arrays de negócio, apenas telemetria omitida; todos os códigos HTTP iguais.
- OpenAPI gerado e validado por chamada HTTP, com 6 rotas e schemas. Capturas reais dos 6 endpoints depois da medição.
- Dockerfile multi-stage e Compose fornecidos; `docker compose config --quiet` passou. Build Docker **bloqueado** ao baixar camadas da imagem oficial Microsoft, HTTP 403 em centralus.data.mcr.microsoft.com; tentativa via daemon também falhou. Não foi possível validar runtime dentro do contêiner. Nenhuma verificação TLS desabilitada. Permitir o CDN no ambiente e repetir build/health antes do aceite de contêiner. Build e publicação nativos e execução HTTP completos. URLs assinadas removidas dos logs antes de versionar.

## Reproduzir

Na raiz, banco original, conferindo inventário e hashes. Veja [backend/README](../../../../backend/README.md) para start, testes e Docker. SDK 10 e runtime 8 para regressão. Não sobrescrever evidências versionadas.

```bash
ASIS=docs/benchmark/as-is/backend
RUN=/tmp/cr-tobe-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$RUN"
bash "$ASIS/start-db.sh"
dotnet build backend/CrDigital.slnx -c Release
ASPNETCORE_URLS=http://127.0.0.1:3300 dotnet backend/CrDigital.Api/bin/Release/net10.0/CrDigital.Api.dll > "$RUN/api.log" 2>&1 &
API_PID=$!
curl -fsS --retry 10 --retry-connrefused http://127.0.0.1:3300/health
set -o pipefail
python "$ASIS/benchmark.py" --pid "$API_PID" --out "$RUN" --warmup 3 --repeat 30 | tee "$RUN/benchmark.log"
PYTHONDONTWRITEBYTECODE=1 python backend/tests/compare_benchmarks.py --as-is "$ASIS" --to-be "$RUN"
PYTHONDONTWRITEBYTECODE=1 python "$ASIS/capture_prints.py" --out "$RUN"
kill "$API_PID"
```

Reproduzir DB suplementar: API legada em 3301, TO-BE em 3300, mesmo banco, sem outros clientes; `python backend/tests/db_resources.py --out /tmp/db-resources.csv`. Para regressão convencional (legado 3300, TO-BE 3301): `python backend/tests/regression.py --out /tmp/regression.json`.

## Limitações e evidências

Uma execução primária de cada versão, ambiente virtualizado, cache quente não determinístico, diferenças de runtime, ordem fixa, sem concorrência/endurance. Não generalizar ganhos para toda massa/produção. Contratos ordinários confirmados; detalhes de erros internos e entradas extremas não reproduzem fragilidades do legado, ver [decisões](../../../../backend/DECISOES.md).

Arquivos: ambiente, inventário de índices, hashes e contagens, summary/requests/resources CSV, comparação percentual, todos os corpos JSON, 6 capturas, logs de build/publish/testes/regressão/equivalência e impedimento Docker. `openapi.json` é o documento retornado pelo serviço em execução. Preservação do legado e AS-IS confirmada por Git. Issue #2 permanece aberta; PR para develop, sem merge pelo agente.
