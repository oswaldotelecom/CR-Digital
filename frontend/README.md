# CR Digital — Frontend Angular
Interface somente de consulta para os seis GETs existentes. Angular 20 standalone, TypeScript estrito, signals, carregamento lazy por rota, HttpClient centralizado, cancelamento de consultas anteriores e componentes compartilhados.
## Executar
Node 22+ (testado com 24), npm e API disponível. Na pasta frontend:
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
