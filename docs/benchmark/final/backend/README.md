# Preparação do benchmark definitivo — Backend CR Digital

**Responsável:** Serjão · **Revisão:** Clarinha · **Autorização de execução:** pendente do Tech Lead.
**Estado:** somente preparação; nenhuma carga HTTP, benchmark definitivo, medida nova ou estimativa foi executada/produzida nesta etapa.

## Reaproveitamento e escopo

- [AS-IS backend](../../as-is/backend/README.md): commit inicial `42540047c640d51b40fd97557a9b8c01249ab1ec` (tag baseline-legado); coleta histórica sequencial de 30 requisições por rota, 3 aquecimentos, p50/p95, telemetria SQL e /proc.
- [TO-BE backend](../../to-be/backend/README.md): mesma metodologia histórica, sem novos índices; regressão e comparação de 198 respostas. Não sobrescrever nenhuma evidência.
- [TO-BE banco](../../to-be/database/README.md) e [integração Docker](../../../integracao/docker/backend/README.md): migrations aprovadas, verificação de integridade e rede; aproveita o SQL de integridade de Cleitinho em modo somente leitura. Não altera os arquivos da squad.
- `collect.py` importa rotas, chaves esperadas, nearest-rank, leitor /proc e escritor CSV do script AS-IS. Acrescenta p99, concorrência, taxa de erros, RPS, SQL por fase e contadores Docker one-shot; estes contadores foram usados na coleta suplementar anterior para evitar janela de 2 s do docker stats.
- Scripts de benchmark antigos permanecem intactos. Nenhum código da API/legado é alterado; `servico=cr-digital-legado` permanece obrigatório no health de ambas.

## Perfis propostos para revisão

| Perfil | AS-IS | TO-BE | Interpretação |
|---|---|---|---|
| `backend-control` | .NET 8, banco original, 15 índices | .NET 10, **mesmo banco original**, 15 índices | Isola troca do backend/runtime e do acesso a dados |
| `integrated` | .NET 8, banco original, 15 índices | .NET 10, clone de mesma massa com 23 índices aprovados | Ganho integrado; não atribuir exclusivamente ao backend |

Executar e reportar os perfis separadamente. O segundo inclui o efeito dos índices, não uma comparação controlada exclusivamente do código. A documentação e script não aplicam migrations; usar clone otimizado aprovado, previamente provisionado conforme instruções de Cleitinho/integração. Confirmar checksums, constraints, colunas e a definição dos índices antes e depois. Nenhum dado real/produção.

### Matriz obrigatória

| Rota reproduzida | Parâmetro | Resultado esperado |
|---|---|---|
| GET /health | nenhum | 200, status ok, banco postgres, servico cr-digital-legado |
| GET /api/reunioes | nenhum | 200, itens |
| GET /api/dashboard/1 | planta 1, dias padrão | 200, snapshots |
| GET /api/piaps | nenhum | 200, itens |
| GET /api/escalonamentos | nenhum | 200, itens |
| GET /api/reunioes/1/resumo | reunião 1 | 200, reuniao |

Parâmetros idênticos ao AS-IS histórico. Filtros e casos negativos permanecem cobertos pelo script existente `backend/tests/regression.py`; não misturar essas chamadas com janela de medição.

## Condições controladas propostas

- Máquina exclusiva, Linux x86_64, mesma instância e configuração PostgreSQL 16, mesmos recursos (CPU quota, RAM, swap, storage, rede loopback). Registrar ambiente, SHAs Git, hashes das DLLs, SDK/runtimes, imagem DB, CPU/RAM cgroup e configurações PostgreSQL.
- Release nativo em ambos os backends, na mesma porta 3300; banco em Docker no mesmo host e mesma porta 55432. Não comparar um backend nativo com outro em contêiner. Este estudo mede backend e banco; comparação Docker end-to-end é outro cenário e requer metodologia própria. A integração Docker já foi validada separadamente.
- Mesma massa dos CSVs versionados; conferir SHA-256 e integridade completa do DB original/clone, além do inventário de índices (15/23).
- Parar **somente** processos próprios de homologação antes da execução; não parar serviços de terceiros. Nenhum outro cliente HTTP, healthcheck Docker, frontend, suite de teste, carga ou processo concorrente; sem tráfego de outras bases do contêiner. Se não for possível garantir exclusividade, interromper e documentar.
- Concorrência fechada: 1 e 4 workers (uma requisição ativa por worker), sem taxa alvo e sem pausas artificiais. Uma rota por fase; 12 requisições de aquecimento e 200 medidas por rota, para p99 com pelo menos 100 amostras válidas (se houver menos, não aceitar p99 como conclusivo). 3 rodadas pareadas para cada concorrência. Ordem de versões AB, BA, AB; mesmas rotas e parâmetros, mesma ordem que histórico. Processo novo por versão/rodada/concorrência; mesma prontidão, sem clientes externos. Total planejado por versão/perfil: 7.200 medidas e 432 aquecimentos; não são resultados.
- Cache quente operacional: não limpar page cache, não reiniciar DB; 12 aquecimentos por rota, mesma política. Alternância reduz mas não elimina efeito de ordem/cache. Não há garantia de estado de cache físico exatamente igual. Registrar cache/ram inicial, atividade e eventual contaminação. Não extrapolar para cold-start.
- Histogramas/p99 calculados de respostas bem-sucedidas (timeout e falhas contabilizados separadamente). Tempo cliente até leitura completa do corpo, timeout 120 s. Sem retry de amostras. RPS fechado = total de tentativas / tempo de parede do bloco; RPS útil = sucessos / tempo. Não inferir capacidade de produção.
- Reproduzir sem mudança de perfil, versões ou limite de recursos durante rodadas; outras concorrências exigem revisão, não misturar.

## Métricas, dados brutos e critérios

| Métrica | Método |
|---|---|
| p50/p95/p99 | nearest-rank de latências válidas por rota/rodada/concorrência |
| RPS total e útil | tentativas e sucessos / duração da fase; inclui agendamento e processamento no cliente |
| Erros | HTTP diferente de 200, transporte/timeout, JSON fora do contrato mínimo; percentual sobre todas as tentativas |
| SQL | `consultas_sql` em cada resposta válida ou disponível; total e média sobre todas as tentativas somente com cobertura completa |
| SQL health | delta de `consultasAcumuladas` entre sondas externas antes/depois da fase, descontar o SQL da sonda final; contagem agregada (um SQL por health bem-sucedido), sem atribuição individual em concorrência. Se falha/contaminação, N/D |
| CPU API | delta acumulado /proc por fase, s e % de núcleo, não % da máquina |
| Memória API | RSS nos limites e amostras (~200 ms); pico amostrado, não alocação por requisição |
| CPU DB | delta do contador cumulativo Docker one-shot, s e % de núcleo |
| Memória DB | usage menos inactive_file, limites e pico amostrado; cache/atividade de todas as bases do contêiner incluídos |
| Equivalência | comparação estrita de status, chaves, valores e arrays; remover somente telemetria de topo (tempo_ms, consultas_sql, ultimaRequisicaoEm, consultasAcumuladas) |

As sondas de health externas à janela são registradas conceitualmente pela metodologia, e não contam como amostra medida. Monitor de recursos tem overhead, amostras de memória não capturam picos mais curtos que o intervalo; CPU de contêiner inclui atividade de fundo. Limites de CPU/memória, espaço em disco, exclusividade e configuração DB devem ser verificados antes de cada perfil. Rodadas incompletas ou contadores reiniciados não se tornam resultados conclusivos. Em caso de erros de requisição, coletar e reportar o percentual real, sem ocultar falhas; se aquecimento/monitor falhar, abortar com evidência parcial e diagnosticar. Em nenhum caso inventar métricas ausentes.

## Procedimento futuro — somente após aprovação expressa

Pré-requisitos: Python 3 (stdlib), Bash, Linux /proc, Docker local e socket stats acessível, curl, ss, .NET SDK 10 e runtimes 8/10; PostgreSQL carregado e clone aprovado quando perfil integrado. Conferir documentação da squad. Usar uma máquina dedicada; não executar este procedimento agora.

Na raiz do checkout atualizado e autorizado, registre as revisões exatas que serão usadas. Confirme que `legado/` é idêntico à baseline e que a versão do backend é a homologada. Compile Release em diretório externo, preserve saída dos builds e SHA. Exemplo a ser executado **apenas após aprovação**:

```bash
git diff --exit-code baseline-legado -- legado
export LEGACY_COMMIT=$(git rev-parse baseline-legado)
export TOBE_COMMIT=$(git rev-parse HEAD)
dotnet build legado/Legado.csproj -c Release --artifacts-path /tmp/cr-final-legacy
dotnet build backend/CrDigital.Api/CrDigital.Api.csproj -c Release --artifacts-path /tmp/cr-final-tobe
export LEGACY_DLL=/tmp/cr-final-legacy/bin/Legado/release/Legado.dll
export TOBE_DLL=/tmp/cr-final-tobe/bin/CrDigital.Api/release/CrDigital.Api.dll
# confirme DLLs, runtime e disponibilidade exclusiva da porta 3300
# DBs fictícios: pgr_teste (original) e pgr_docker_integration (clone otimizado)
export CR_BENCH_ORIGINAL_DB=pgr_teste CR_BENCH_OPTIMIZED_DB=pgr_docker_integration
bash docs/benchmark/final/backend/run_pair.sh --execute-approved backend-control /tmp/cr-final-control-01
bash docs/benchmark/final/backend/run_pair.sh --execute-approved integrated /tmp/cr-final-integrated-01
```

O runner NÃO cria, migra ou derruba bancos. Exige diretório novo, coleta de inventário antes/depois, e inicializa apenas processos próprios. Falha se porta ocupada, integridade diverge ou evidência incompleta. Os scripts de execução exigem `--execute-approved` explicitamente; não usar sem autorização real. Os comandos de exemplo não foram executados nesta etapa. Para gerar comparação de uma execução completa já existente (sem carga adicional):

```bash
PYTHONDONTWRITEBYTECODE=1 python docs/benchmark/final/backend/compare.py /tmp/cr-final-control-01
```

Saída prevista por perfil:

- `environment.txt`, `*-integrity.txt`, `*-indexes.txt`, `db-settings.txt`, `csv-check.log`: contexto e integridade.
- `round-*-c*-{as-is,to-be}/`: manifesto, requests.csv, responses.jsonl, resources.csv e summary.csv (dados brutos por rodada), e logs de API/prontidão fora do diretório.
- `comparison-rounds.csv`, `comparison-summary.csv`, `equivalence.json`: comparação e regressão; agregação usa mediana da métrica de cada rodada, não percentil de amostras agrupadas. Ganho = redução % para latência, erros, SQL e recursos; aumento % para RPS. Baseline zero ou dado ausente = N/D, sem divisão por zero.
- `complete`: confirma todas as fases e inventário final. Reportar divergências e eventuais regressões, sem afirmar aprovação se status de processo não for zero.

Preencher [MODELO-RELATORIO.md](MODELO-RELATORIO.md) após execução aprovada. Preservar resultados brutos e revisar logs antes de publicação (somente massa sintética; nunca segredos).

## Validação desta preparação (sem execução real)

```bash
cd docs/benchmark/final/backend
bash -n run_pair.sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_preparation.py
PYTHONDONTWRITEBYTECODE=1 python collect.py --help
PYTHONDONTWRITEBYTECODE=1 python compare.py --help
```

Validação offline de sintaxe, argumentos e métricas sintéticas. Não comprova execução do harness com serviços reais; próxima etapa depende de autorização e verificação de exclusividade, runtimes/DB/porta. Nenhum benchmark definitivo iniciado.
