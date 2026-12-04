# Issue #4 — integração Docker frontend, API .NET 10 e PostgreSQL otimizado

Dudu | Clarinha e Tech Lead | 04/12/2026. Branch `feat/issue-4-frontend-integracao`, base develop `f4887d39a4c1ca4460a22841dcd6b95aeb60d08f`. Evidências anteriores preservadas. Não foram executados benchmarks definitivos.

## Topologia e resultado
- PostgreSQL 16.16 em Docker, rede `cr-digital_default`. Clone isolado `pgr_issue4_integracao` criado a partir de `pgr_teste` e aplicada a migration aprovada da issue #3; oito índices válidos, 20.000 reuniões, 8.000 PIAPS, 12.000 snapshots. Base original sem alteração de índices.
- API real Serjão .NET 10 publicada em Release pelo SDK 10.0.404 e executada no host na porta 3301 apontando para o clone; health 200 e OpenAPI 3.1.1 com seis rotas. Identificador legado no health é compatibilidade deliberada do backend, não significa que a API antiga foi usada.
- **Frontend executado em Docker Compose**, imagem construída do Dockerfile corrigido, Node 22, usuário não root, porta 4202, proxy para API real. Navegador usa apenas a origem frontend. No ambiente Cloud, host.docker.internal aponta para o gateway do daemon e retornou ECONNREFUSED; o IP do executor que hospeda a API foi usado como API_TARGET, após confirmar GET health 200 pelo contêiner.
- **Impedimento:** build do Dockerfile original do backend falhou ao buscar blob de SDK .NET 10 (centralus.data.mcr.microsoft.com, Forbidden). Não foi alterado o Dockerfile de Serjão nem contornada a política de rede. Assim, API em contêiner e comunicação DNS frontend → backend não foram validadas; topologia híbrida real (frontend e banco Docker, API host) foi validada. O Compose frontend utiliza por padrão `http://backend:3300` para a futura topologia completa. Não confundir as duas configurações.

## Ajustes de integração
- `frontend/compose.yml`: serviço independente compartilhando rede externa, URL upstream e porta configuráveis.
- `frontend/Dockerfile`: propriedade dos arquivos de runtime para o usuário node (corrige EACCES ao iniciar server.cjs); CA opcional via segredo BuildKit para npm ci, sem desabilitar TLS ou incluir a CA na imagem. Primeira tentativa npm ci sem CA falhou (Exit handler never called). Tentativas temporárias com CA e cache offline construíram a imagem, mas a inicialização expôs EACCES; corrigida e imagem final reconstruída.
- `frontend/tests/integration-docker.spec.ts`: verificações adicionais de gráficos, indicadores, atualização de snapshots, status e detalhes de PIAPS. Primeiro teste adicional falhou por seletor de label exato; corrigido para seletor acessível por role. Sem alteração visual, funcionalidade nova, escrita, mudança de API ou código de backend/banco.
- npm ci apontou 11 vulnerabilidades na árvore de dependências (10 moderadas, 1 alta); não foi avaliada exposição no bundle runtime nem aplicada atualização automaticamente. Encaminhar para análise separada da squad.

## Comandos reproduzíveis
Na raiz; usar exclusivamente banco de desenvolvimento isolado, não produção. Criar clone somente se nome inexistente, respeitando conexões no template. Não reaplicar migration a clone já indexado.
```sh
docker compose ps
docker compose exec -T pgr-postgres psql -U pgr_dev -d postgres -v ON_ERROR_STOP=1 -c 'CREATE DATABASE pgr_issue4_integracao TEMPLATE pgr_teste'
docker compose exec -T pgr-postgres psql -U pgr_dev -d pgr_issue4_integracao -v ON_ERROR_STOP=1 < sql/migrations/003_20261204_indice_performance.up.sql
# tentativa original (bloqueada pelo registry)
docker build -t cr-digital-backend:issue4-integracao backend
# execução real alternativa, com SDK .NET 10 disponível no PATH
dotnet publish backend/CrDigital.Api/CrDigital.Api.csproj -c Release --artifacts-path /tmp/issue4-build -o /tmp/issue4-api
ASPNETCORE_URLS=http://0.0.0.0:3301 PGR_DB_NAME=pgr_issue4_integracao dotnet /tmp/issue4-api/CrDigital.Api.dll
# em outro terminal: build final, incluindo CA da sessão apenas se necessária
docker build --secret id=proxy_ca,src="$CODEX_PROXY_CERT" -t frontend-frontend frontend
docker compose -f frontend/compose.yml config --services
# ambiente local convencional usa host.docker.internal; nesta Cloud testar IP do executor:
IP=$(hostname -I | awk '{print $1}')
CR_FRONTEND_PORT=4202 API_TARGET="http://$IP:3301" docker compose -f frontend/compose.yml up -d --no-build --force-recreate
curl -fsS http://localhost:4202/health
docker compose -f frontend/compose.yml ps
docker compose -f frontend/compose.yml exec -T frontend id
cd frontend
FRONTEND_URL=http://localhost:4202 CHROMIUM_PATH=/usr/bin/chromium EVIDENCE_DIR="$PWD/../docs/benchmark/to-be/frontend/integracao-docker/frontend-container" npm test
```
No ambiente executado, o dotnet está em /workspace/.cr-digital-tools/dotnet/dotnet e a publicação foi feita em /workspace/.cr-digital-tools/issue4-integration-api, com cache NuGet provisionado. Para não sobrescrever as evidências, use EVIDENCE_DIR novo em futuras rodadas.

## Evidências
- `banco.log`, `ambiente.txt`: criação e confirmação de índices, versões, conexão e volumes.
- `build-backend.log`: impedimento do registry, URL assinada omitida; `build-backend-local.log`, `api-local.log`: compilação e execução bem-sucedidas da API real.
- `build-frontend*.log`, `container-permission.log`: tentativas e build final.
- `compose-up.log`, `compose-ps.txt`, `health.json`: configuração executada, contêiner ativo, usuário e saúde.
- `api-local/`: primeira validação fora do Docker (9 testes existentes aprovados; seletor do primeiro teste adicional corrigido, 2 adicionais aprovados na repetição).
- `frontend-container/`: validação final no contêiner, cinco screenshots reais, logs e telemetria de testes. Tempos individuais registrados automaticamente pelo teste são diagnóstico funcional, não comparação de desempenho nem benchmark definitivo.

## Pendência
Liberar acesso ao registry oficial do SDK/runtime .NET 10, construir o backend com seu Dockerfile e repetir os testes usando o nome de serviço backend na rede compartilhada e a base indexada. Não fazer merge até revisão da Clarinha e autorização do Tech Lead.

## Resultado final dos testes
**11/11 aprovados (12,7 s de execução da suíte).** Cinco telas com GET funcional e health 200, gráficos e indicadores, filtros de reunião/PIAPS/escalonamentos, sete abas, navegação, viewport móvel, estado vazio, 404, erro 500 interceptado para teste e retry. Capturas obtidas com Chromium headless, viewport 1440 × 1000, sem mocks para os cinco fluxos reais. O erro interceptado é exclusivamente teste de resiliência e não constitui evidência de erro real do servidor.
