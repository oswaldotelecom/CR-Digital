# CR Digital — Backend TO-BE (.NET 10 LTS)

API ASP.NET Core para os seis contratos de leitura do legado, usando Npgsql e PostgreSQL 16. Implementação independente: não referencia nem altera `legado/`.

## Executar localmente

Pré-requisitos: Docker Compose, SDK .NET 10, Python 3 para regressão/benchmark.

Na raiz do repositório:

```bash
bash docs/benchmark/as-is/backend/start-db.sh
dotnet build backend/CrDigital.slnx -c Release
ASPNETCORE_URLS=http://localhost:3300 dotnet backend/CrDigital.Api/bin/Release/net10.0/CrDigital.Api.dll
```

A carga inicial utiliza os CSVs existentes e não trunca o banco. Use um banco isolado, nunca de produção. O endpoint `/health` deve indicar `status: ok`, `banco: postgres`. OpenAPI 3.1 em `http://localhost:3300/openapi/v1.json`.

Configuração (variáveis de ambiente):

| Variável | Padrão local |
|---|---|
| ASPNETCORE_URLS | definir explicitamente http://localhost:3300 |
| PGR_DB_HOST | localhost |
| PGR_DB_PORT | 55432 |
| PGR_DB_NAME | pgr_teste |
| PGR_DB_USER | pgr_dev |
| PGR_DB_PASSWORD | senha fictícia de desenvolvimento do compose original |

Não usar as credenciais de desenvolvimento em produção. Forneça requisitos reais de autenticação e TLS via configuração de implantação independente.

### Docker

Na raiz, inicie o banco com o comando anterior; confirme a rede `cr-digital_default` (ou ajuste `PGR_DOCKER_NETWORK`).

```bash
docker compose -f backend/compose.yml up --build -d
curl -fsS http://localhost:3300/health
docker compose -f backend/compose.yml down
```

Pare o processo local da API antes de usar a mesma porta, ou configure `CR_API_PORT`. O Compose backend reutiliza o PostgreSQL, não cria nem migra tabelas.

## Contratos

| GET | Filtros opcionais | Limite |
|---|---|---|
| /health | — | — |
| /api/reunioes | plantaId, nivel, turno (A/B/C ou MANHA/TARDE/NOITE) | 12 |
| /api/dashboard/{plantaId} | dias (1–30, padrão 10) | Até 30 snapshots |
| /api/piaps | status, top3 (true/false, sim/nao, 1/0) | 12 |
| /api/escalonamentos | nivelOrigem, nivelDestino | 15 |
| /api/reunioes/{id}/resumo | — | Documento completo |

Mantidos formatos JSON, campos de telemetria, limites, filtros, ordenação de resultados e erros ordinários 400/404/405. `dias` limita snapshots, não dias corridos. A string de identificação do health permanece `cr-digital-legado` por compatibilidade. A documentação gerada inclui modelos de resposta, parâmetros e códigos de status.

## Testes

```bash
# Independentes do banco
dotnet test backend/CrDigital.Tests/CrDigital.Tests.csproj -c Release --filter 'Category!=Integration'
# Com API e banco ativos (ajuste a porta)
CR_TEST_URL=http://127.0.0.1:3300 dotnet test backend/CrDigital.Tests/CrDigital.Tests.csproj -c Release
```

Regressão: execute o legado em 3300 e o novo backend em 3301, ambos com o mesmo banco original (sem alterações). Na raiz:

```bash
python backend/tests/regression.py --out /tmp/regression.json
```

A comparação exige igualdade de status HTTP, chaves e valores JSON, inclusive ordenação de arrays e timestamps de domínio. Remove apenas quatro campos variáveis de telemetria no primeiro nível. Inclui as respostas AS-IS versionadas e chamadas reais aos dois serviços.

Benchmark e resultados: [relatório TO-BE](../docs/benchmark/to-be/backend/README.md). Use a metodologia AS-IS inalterada; veja também [decisões](DECISOES.md).

## Organização

- `CrDigital.Api/Program.cs`: configuração DI, HTTP, exceções, OpenAPI.
- `Database.cs`: acesso assíncrono parametrizado, datasource singleton com pooling nativo Npgsql e telemetria por requisição.
- `Rotinas.cs`, `Indicadores.cs`, `Resumo.cs`: serviço de leitura e projeções agrupadas, sem N+1.
- `Contract.cs`: regras de negócio e validações isoladas.
- `Contracts.cs`: modelos do contrato para OpenAPI.
- `CrDigital.Tests/`: testes unitários e integração; `tests/`: scripts de regressão e recursos do banco.
