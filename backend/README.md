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

Na raiz, inicialize e carregue o banco com o script anterior. O backend reutiliza
a rede externa do Compose de PostgreSQL (padrão `cr-digital_default`) e não
cria, migra nem trunca tabelas. Aplique migrations aprovadas apenas no banco
de teste dedicado, conforme a documentação do banco.

```bash
docker compose -f backend/compose.yml up --build -d --wait --wait-timeout 60
curl -fsS http://localhost:3300/health
docker compose -f backend/compose.yml down
```

A prontidão do contêiner usa o próprio `GET /health`, que consulta PostgreSQL.
Como o banco pertence a outro projeto Compose, não há `depends_on` entre os
projetos. Se o banco estiver indisponível, a API pode iniciar, mas fica não
saudável e responde HTTP 500 no health até recuperar. Não reinicialize nem
remova o volume do banco a partir do Compose backend. Para executar em paralelo
com a API nativa, altere `CR_API_PORT`.

Variáveis do Compose (padrões para desenvolvimento local):

| Variável externa | Mapeamento ou finalidade | Padrão |
|---|---|---|
| PGR_DB_HOST | PGR_DB_HOST no contêiner | pgr-postgres |
| CR_DB_PORT | PGR_DB_PORT no contêiner | 5432 |
| PGR_DB_NAME | PGR_DB_NAME no contêiner | pgr_teste |
| PGR_DB_USER | PGR_DB_USER no contêiner | pgr_dev |
| PGR_DB_PASSWORD | PGR_DB_PASSWORD no contêiner | senha fictícia original |
| PGR_DOCKER_NETWORK | rede externa | cr-digital_default |
| CR_API_PORT | porta publicada no host | 3300 |
| DOTNET_SDK_IMAGE | base SDK | mcr.microsoft.com/dotnet/sdk:10.0 |
| DOTNET_ASPNET_IMAGE | base ASP.NET | mcr.microsoft.com/dotnet/aspnet:10.0 |

`CR_DB_PORT` evita confundir a porta interna PostgreSQL (5432) com
`PGR_DB_PORT` usada pelo Compose original para publicar a porta no host
(55432). Não use as credenciais fictícias fora do ambiente de teste.

#### Alternativa para ambiente com CDN Microsoft indisponível

As imagens Microsoft permanecem o padrão. Em linux/amd64, a alternativa usa
Debian oficial e os arquivos SDK/ASP.NET Runtime oficiais da Microsoft,
fixados por versão e verificados por SHA-512 do release. Executa o mesmo
Dockerfile multi-stage e o mesmo código da API:

```bash
bash backend/build-dotnet-bases.sh
export DOTNET_SDK_IMAGE=cr-digital/dotnet-sdk:10.0.404
export DOTNET_ASPNET_IMAGE=cr-digital/aspnet:10.0.15
docker compose -f backend/compose.yml build
docker compose -f backend/compose.yml up -d --no-build --wait --wait-timeout 60
```

Se houver proxy HTTPS gerenciado e o NuGet indicar cadeia de certificados
não confiável, use o bundle CA confiável do host como secret temporário de
build. Não desabilite TLS e não inclua o certificado na imagem.

```bash
export CR_BUILD_CA_FILE=/etc/ssl/certs/ca-certificates.crt
docker compose -f backend/compose.yml -f backend/compose.build-ca.yml build
docker compose -f backend/compose.yml up -d --no-build --wait --wait-timeout 60
```

[Relatório e evidências da integração Docker](../docs/integracao/docker/backend/README.md).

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
