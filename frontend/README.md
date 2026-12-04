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
Com build servido e API legada disponível:
```sh
npx playwright install chromium
npm test
```
Alternativamente defina CHROMIUM_PATH para Chromium instalado. FRONTEND_URL altera a origem de teste; EVIDENCE_DIR ativa screenshots e métricas (arquivo JSONL acumulativo).
## Limitações e decisões
Sem escrita, sem endpoints novos. Planta consultada por identificador numérico (não há catálogo); listagens mostram somente o subconjunto retornado e não oferecem paginação fictícia. Dashboard usa valores de snapshot para cards e gráficos e medições detalhadas separadamente, sem agregar registros conflitantes. O parâmetro dias limita quantidade de snapshots; não representa intervalo exato. Autor não é apresentado como responsável formal do PIAP, pois não existe esse campo. Cadeias incompletas são explicitamente identificadas. A consulta de saúde é feita uma vez na abertura do aplicativo. Nenhum dado ausente é sintetizado.
## Integração
Para API .NET 10, alterar API_TARGET e repetir testes/medidas no mesmo build e base equivalente. A validação depende de disponibilidade do backend refatorado. Documentação TO-BE no diretório docs/benchmark/to-be/frontend.

### Integração via Docker Compose

O arquivo `frontend/compose.yml` integra somente o frontend à rede externa já usada pelo PostgreSQL e pelo Compose da API. O navegador acessa o frontend (porta publicada); o servidor Node encaminha GETs pela rede interna, sem CORS. Por padrão `API_TARGET=http://backend:3300`. Não há mudança em design, contratos, banco ou backend. Use `PGR_DOCKER_NETWORK` para outra rede e `CR_FRONTEND_PORT` para outra porta publicada.

Com a API .NET 10 e o PostgreSQL preparados na rede (ver backend/README.md), execute na raiz:

```sh
docker compose -f frontend/compose.yml up --build -d
curl http://localhost:4200/health
# finalizar somente o serviço frontend
docker compose -f frontend/compose.yml down
```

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

Os testes adicionais verificam quatro KPIs, gráficos, semáforos e consulta de snapshots, além de status e detalhes de PIAPS. Evidências da integração e topologia efetivamente validada: `docs/benchmark/to-be/frontend/integracao-docker/`.

Em ambiente Cloud com daemon separado, `host.docker.internal` pode não apontar para a máquina que executa a API. Nesse caso, configure API_TARGET com o endereço alcançável do executor validado por uma consulta health; não altere URLs no bundle Angular.

### Candidato de segurança Angular 22

A linha 22 remove a cadeia vulnerável do Angular CLI, conforme a auditoria do projeto. O runtime Docker usa Alpine da mesma versão do builder e copia somente o executável Node, bibliotecas necessárias e os artefatos da aplicação; não incorpora npm, npx ou node_modules. A etapa de build continua utilizando npm da imagem Node e não deve ser confundida com o runtime entregue. Consulte as evidências e ressalvas em docs/benchmark/to-be/frontend/angular-seguro.
