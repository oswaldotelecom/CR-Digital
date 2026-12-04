# CR Digital — Frontend Angular
Interface somente de consulta para os seis GETs existentes. Angular 22 standalone, TypeScript estrito, signals, carregamento lazy por rota, HttpClient centralizado, cancelamento de consultas anteriores e componentes compartilhados.
## Executar
Node ^22.22.3, ^24.15.0 ou >=26 (validado com 24.22.3 no host e 22.23.5 em Docker), npm e API disponível. Na pasta frontend:
```sh
npm ci
npm start
# http://localhost:4200
# produção
npm run build
npm run serve
```
Defina API_TARGET antes de iniciar (padrão http://localhost:3300). O proxy do dev server e do servidor de produção mantém a mesma origem. A configuração pública config.js permite URL absoluta da API quando esta oferecer CORS; não contém segredos. O servidor de produção usa HTTP para o upstream. Para Docker:
```sh
docker build -t cr-digital-frontend .
docker run --rm -p 4200:4200 --add-host=host.docker.internal:host-gateway -e API_TARGET=http://host.docker.internal:3300 cr-digital-frontend
```
## Testes
Com build servido e API .NET 10 disponível (ou a API legada de referência):
```sh
npx playwright install chromium
npm test
```
Alternativamente defina CHROMIUM_PATH para Chromium instalado. FRONTEND_URL altera a origem de teste; EVIDENCE_DIR ativa screenshots e métricas (arquivo JSONL acumulativo).
## Limitações e decisões
Sem escrita, sem endpoints novos. Planta consultada por identificador numérico (não há catálogo); listagens mostram somente o subconjunto retornado e não oferecem paginação fictícia. Dashboard usa valores de snapshot para cards e gráficos e medições detalhadas separadamente, sem agregar registros conflitantes. O parâmetro dias limita quantidade de snapshots; não representa intervalo exato. Autor não é apresentado como responsável formal do PIAP, pois não existe esse campo. Cadeias incompletas são explicitamente identificadas. A consulta de saúde é feita uma vez na abertura do aplicativo. Nenhum dado ausente é sintetizado.
## Integração
A API .NET 10 e o PostgreSQL otimizado foram validados simultaneamente com o frontend em Docker. Consulte o [parecer final e evidências](../docs/benchmark/to-be/frontend/entrega-final/README.md).

### Integração via Docker Compose

O arquivo `frontend/compose.yml` integra somente o frontend à rede externa já usada pelo PostgreSQL e pelo Compose da API. O navegador acessa o frontend (porta publicada); o servidor Node encaminha GETs pela rede interna, sem CORS. Por padrão `API_TARGET=http://backend:3300`. Não há mudança em design, contratos, banco ou backend. Use `PGR_DOCKER_NETWORK` para outra rede e `CR_FRONTEND_PORT` para outra porta publicada.

Na raiz, com Docker Compose v2 e Node 20+ para o bootstrap do banco, execute os comandos abaixo (não é necessário instalar SDK .NET nem Angular CLI globalmente). Use a massa versionada; não regenere os CSVs. Consulte [bootstrap do banco](../docs/integracao/database/README.md) e [backend](../backend/README.md):

```sh
bash scripts/carga.sh
docker compose -f backend/compose.yml up --build -d --wait --wait-timeout 60
docker compose -f frontend/compose.yml up --build -d
curl -fsS http://localhost:4200/health
# Abra http://localhost:4200 após health OK
# finalizar somente o serviço frontend
docker compose -f frontend/compose.yml down
```

No Windows PowerShell, na raiz do repositório:

```powershell
.\scripts\carga.ps1
docker compose -f backend/compose.yml up --build -d --wait --wait-timeout 60
docker compose -f frontend/compose.yml up --build -d
Invoke-RestMethod http://localhost:4200/health
```

Abra http://localhost:4200 após o health retornar `status: ok`. Para conferir os serviços, execute `docker compose ps`, `docker compose -f backend/compose.yml ps` e `docker compose -f frontend/compose.yml ps`. O frontend publica 4200, a API 3300 e o PostgreSQL 55432 por padrão. Não execute `down -v` nem regenere dados para a homologação. Os testes opcionais são executados na pasta frontend, com Node compatível com Angular 22: `npm ci`, `npx playwright install chromium`, `npm test`. Para a alternativa de bases .NET quando o registry Microsoft estiver indisponível, consulte o [README backend](../backend/README.md#alternativa-para-ambiente-com-cdn-microsoft-indisponível).

Em ambiente com CA corporativa, mantenha a validação TLS ativa e passe o certificado de sessão opcional apenas como segredo do BuildKit (não é incorporado à imagem):
```sh
docker build --secret id=proxy_ca,src="$CODEX_PROXY_CERT" -t frontend-frontend frontend
docker compose -f frontend/compose.yml up -d --no-build
```

Se a API .NET 10 estiver executando no host (por exemplo, porta 3301), use:
```sh
CR_FRONTEND_PORT=4202 API_TARGET=http://host.docker.internal:3301 docker compose -f frontend/compose.yml up -d --no-build
cd frontend
FRONTEND_URL=http://localhost:4202 npm test
```

Os testes adicionais verificam quatro KPIs, gráficos, semáforos e consulta de snapshots, além de status e detalhes de PIAPS. Evidências da integração final dos três contêineres e resultados separados Cloud/Windows: [parecer consolidado](../docs/benchmark/to-be/frontend/entrega-final/README.md#homologação-funcional-e-índice-de-evidências). A pasta integracao-docker registra a etapa híbrida anterior.

Em ambiente Cloud com daemon separado, `host.docker.internal` pode não apontar para a máquina que executa a API. Nesse caso, configure API_TARGET com o endereço alcançável do executor validado por uma consulta health; não altere URLs no bundle Angular.

### Candidato de segurança Angular 22

A linha 22 remove a cadeia vulnerável do Angular CLI, conforme a auditoria do projeto. O builder usa Node 22.23.5 com Alpine 3.24 e npm 10.9.9; o runtime usa Alpine 3.25.0, Node 22.23.5 e UID 1000, sem npm, npx ou node_modules. Ambas as bases estão fixadas por digest no Dockerfile. npm audit do projeto e de produção: zero nos relatórios de 04/12/2026. O npm global do builder ainda contém tar 7.5.22 vulnerável; a imagem final não o contém. O Trivy 0.77.0 reportou zero achados de pacotes OS no runtime, com cobertura comprovada dos 28 achados anteriores, mas metadados EOL/repositório incompletos e cobertura insuficiente de bibliotecas incorporadas ao Node. Isso não é garantia de ausência de vulnerabilidades. Consulte o [parecer consolidado](../docs/benchmark/to-be/frontend/entrega-final/README.md).
