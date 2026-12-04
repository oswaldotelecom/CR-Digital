# Integração Docker — API .NET 10 e PostgreSQL otimizado

**Responsável:** Serjão — Backend Sênior. **Revisão:** Clarinha e Tech Lead.  
**Data:** 04/12/2026 (horários UTC nas evidências). Base: `f4887d3` (develop integrada com PRs da API, PostgreSQL e frontend). Branch: `serjao/integracao-docker`.

## Escopo e resultado

A API .NET 10 foi construída e iniciada em Docker, conectada por DNS de serviço e porta interna 5432 a uma cópia da massa original com a migration aprovada de Cleitinho. Não alteramos código C#, regras de negócio, contratos, testes existentes, frontend, arquivos SQL/Compose do banco, legado ou evidências de benchmark. **Nenhum benchmark definitivo executado.**

| Atividade | Resultado | Evidência |
|---|---|---|
| Build com imagens MCR padrão | Bloqueado (403 do CDN) | mcr-build.log |
| Build das bases alternativas | Aprovado; SHA-512 verificados no host e no build | base-build.log |
| Build da API com Dockerfile multi-stage | Aprovado; restore e publish Release dentro do SDK | build.log |
| Configuração Docker Compose | Aprovado | validation.log |
| Rede interna e usuário não root | Aprovado | runtime-network.log |
| Banco otimizado | 23 índices válidos (15 originais + 8 aprovados) | database.log, migration.log, optimized-indexes.txt |
| API inicia com banco indisponível | HTTP 500, unhealthy; recupera HTTP 200, healthy sem restart | readiness.log, health-offline.json, health-recovered.json |
| Seis GETs obrigatórios | 6/6 HTTP 200, igualdade JSON com TO-BE | smoke.log, responses/ |
| Testes automatizados | 55/55 (42 unitários, 13 integração), zero falhas | tests.log |
| Regressão existente | 39/39, incluindo filtros, erros e respostas completas | regression.log, regression.json |
| Rede padrão do projeto | `up --wait` saudável; conexão confirmada pelo PostgreSQL | compose-network.log |
| Integridade | Checksums, contagens, constraints e colunas do clone iguais ao original | integrity-*.txt, validation.log |

### Imagens, impedimento e solução

Nesta sessão a política de rede autoriza MCR mas não seu CDN de blobs (HTTP 403 reproduzido). As imagens oficiais `mcr.microsoft.com/dotnet/{sdk,aspnet}:10.0` continuam padrão; não foi possível validar essas imagens diretamente. A alternativa reproduzível linux/amd64 utiliza Debian bookworm-slim oficial e os binários de distribuição Microsoft SDK 10.0.404 / ASP.NET Runtime 10.0.15, verificados contra SHA-512 do metadata de release Microsoft. A imagem de execução construída contém Microsoft.NETCore.App 10.0.15 e Microsoft.AspNetCore.App 10.0.15; usuário `app` (1654). O Dockerfile de aplicação é o mesmo para ambos os caminhos, com bases parametrizadas.

O primeiro restore das bases alternativas encontrou proxy CA não confiável (NU1301, log preservado). O override opcional `compose.build-ca.yml` montou o bundle confiável do host como secret BuildKit **somente no restore**. TLS e verificação de pacotes permaneceram habilitados; não é necessário copiar o CA para a imagem nem alterar política de rede. URLs assinadas omitidas dos logs. A validação com o caminho MCR direto permanece pendente da liberação do CDN; o caminho alternativo está validado ponta a ponta.

### Banco e disponibilidade

O banco original `pgr_teste` tinha apenas 15 índices; criamos uma cópia `pgr_docker_integration` com TEMPLATE e aplicamos integralmente a migration existente `003_20261204_indice_performance.up.sql`. Não alteramos a migration, banco original nem os arquivos de Cleitinho. A comparação pelo SQL de integridade versionado confirma idênticas contagens/checksums, colunas e constraints; apenas os 8 índices a mais no clone. Há 20.000 reuniões e 64.000 medições na cópia.

O teste iniciou API numa rede temporária que inicialmente não continha PostgreSQL: o processo permaneceu em execução e `GET /health` retornou 500 com `banco=offline`. O Docker sinalizou `unhealthy`. Quando o PostgreSQL foi conectado à rede temporária, o mesmo contêiner da API ficou `healthy` (HTTP 200, banco postgres, restart count=0). Confirmados IP e DNS internos pelo Docker e sessão do banco via `pg_stat_activity`. Não foi necessário parar/reiniciar o PostgreSQL. A rede temporária foi removida; no final, a API foi recolocada na rede padrão `cr-digital_default` com `up --wait` saudável e banco otimizado. O health atesta conectividade, não substitui a carga/migration do esquema; os seis GETs reais atestaram a carga.

## Comandos de reprodução

Execute na raiz em ambiente de teste isolado. Não execute o clone se já existir; escolha outro nome de banco antes de aplicar a migration. Não utilize massa ou credenciais reais. Preserve o banco original e o volume.

```bash
# Banco original carregado e saudável (script existente, sem truncamento)
bash docs/benchmark/as-is/backend/start-db.sh
docker compose exec -T pgr-postgres createdb -U pgr_dev -T pgr_teste pgr_docker_integration
docker compose exec -T pgr-postgres psql -v ON_ERROR_STOP=1 -U pgr_dev -d pgr_docker_integration \
  < sql/migrations/003_20261204_indice_performance.up.sql
# inventário: esperar 23 índices no clone
docker compose exec -T pgr-postgres psql -U pgr_dev -d pgr_docker_integration -Atc \
  "select indexname,indexdef from pg_indexes where schemaname='public' order by indexname"
# Caminho padrão (403 observado nesta sessão)
docker compose -f backend/compose.yml build
# Alternativa validada, quando imagens MCR indisponíveis
bash backend/build-dotnet-bases.sh
export DOTNET_SDK_IMAGE=cr-digital/dotnet-sdk:10.0.404 DOTNET_ASPNET_IMAGE=cr-digital/aspnet:10.0.15
export CR_BUILD_CA_FILE=/etc/ssl/certs/ca-certificates.crt
docker compose -p cr-docker-integration -f backend/compose.yml -f backend/compose.build-ca.yml build
export PGR_DB_NAME=pgr_docker_integration CR_API_PORT=3310
docker compose -p cr-docker-integration -f backend/compose.yml up -d --no-build --wait --wait-timeout 60
# Verificação de rede e runtime sem imprimir senha
cid=$(docker compose -p cr-docker-integration -f backend/compose.yml ps -q backend)
docker exec "$cid" getent hosts pgr-postgres
docker exec "$cid" dotnet --list-runtimes
docker exec "$cid" printenv PGR_DB_HOST PGR_DB_PORT PGR_DB_NAME PGR_DB_USER
docker compose exec -T pgr-postgres psql -U pgr_dev -d pgr_docker_integration -Atc \
  "select datname,usename,client_addr,state from pg_stat_activity where datname='pgr_docker_integration' and client_addr is not null"
for path in /health /api/dashboard/1 /api/reunioes /api/reunioes/1/resumo /api/piaps /api/escalonamentos; do
  curl -fsS "http://127.0.0.1:3310$path"; echo
done
CR_TEST_URL=http://127.0.0.1:3310 dotnet test backend/CrDigital.slnx -c Release
# Legado executado em 3301 nesta sessão, API Docker 3310.
# Use porta do seu processo legado e confirme que aponta para a mesma massa.
python backend/tests/regression.py --legacy http://127.0.0.1:3301 --new http://127.0.0.1:3310 --out /tmp/docker-regression.json
# verificação de integridade (somente leitura)
for b in pgr_teste pgr_docker_integration; do
  docker compose exec -T pgr-postgres psql -X -A -t -v ON_ERROR_STOP=1 -U pgr_dev -d "$b" \
    < docs/benchmark/to-be/database/integridade.sql > "/tmp/docker-integrity-$b.txt"
done
diff -u /tmp/docker-integrity-pgr_teste.txt /tmp/docker-integrity-pgr_docker_integration.txt
```

Para reproduzir indisponibilidade inicial (somente em ambiente isolado, com o clone e imagem já prontos):

```bash
docker compose -p cr-docker-integration -f backend/compose.yml down
export PGR_DOCKER_NETWORK=cr-docker-readiness
docker network create "$PGR_DOCKER_NETWORK"
docker compose -p cr-docker-integration -f backend/compose.yml up -d --no-build
cid=$(docker compose -p cr-docker-integration -f backend/compose.yml ps -q backend)
# aguarde a API ouvir, depois confirme HTTP 500
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:3310/health
# aguarde health=unhealthy (até os retries configurados)
docker inspect -f '{{.State.Health.Status}}' "$cid"
docker network connect --alias pgr-postgres "$PGR_DOCKER_NETWORK" pgr-postgres
# aguarde a sondagem seguinte; não recrie a API
docker inspect -f '{{.Id}} {{.State.Health.Status}} {{.RestartCount}}' "$cid"
curl -fsS http://127.0.0.1:3310/health
docker compose -p cr-docker-integration -f backend/compose.yml down
docker network disconnect "$PGR_DOCKER_NETWORK" pgr-postgres
docker network rm "$PGR_DOCKER_NETWORK"
export PGR_DOCKER_NETWORK=cr-digital_default
docker compose -p cr-docker-integration -f backend/compose.yml up -d --no-build --wait --wait-timeout 60
```

## Arquivos e próximos passos

Alterações limitadas ao Dockerfile, Compose backend, override CA, bases alternativas e documentação/evidências novas. Registros de build/runtime não incluem credenciais nem URLs assinadas. O clone otimizado e o serviço backend em 3310 permanecem disponíveis nesta instância para revisão. Não presumir que processos sobreviverão a nova sessão. Não houve merge, fechamento de issue ou benchmark definitivo. Aguarda revisão técnica da Clarinha e aprovação do Tech Lead.
