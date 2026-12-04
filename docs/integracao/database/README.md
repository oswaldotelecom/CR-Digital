# Integração Docker — PostgreSQL (Cleitinho)

**Destinatários:** Clarinha, Tech Lead e Serjão. **Referência:** issue #3 / PR #9 aprovados.  
**Branch:** cleitinho/docker-integracao-db, base develop `f4887d39a4c1ca4460a22841dcd6b95aeb60d08f`. Data: 04/12/2026; timestamps de logs em UTC. Nenhum benchmark definitivo executado.

## Configuração validada

- Serviço e nome de container: pgr-postgres; imagem postgres:16-alpine (observada PostgreSQL 16.16); Docker 29.9.2 e Compose 2.40.3; Node 24.22.3.
- Volume original `cr-digital_pgr_postgres_data` montado em /var/lib/postgresql/data, mantido antes e depois de recriação/restart. Porta interna TCP 5432 e porta publicada padrão 55432.
- Health check `pg_isready -h 127.0.0.1 -U pgr_dev -d pgr_teste` em TCP; evita considerar disponível o servidor temporário do entrypoint durante initdb. Health mede disponibilidade do servidor, não integridade da massa; bootstrap valida a massa e os índices separadamente.
- Compose config --quiet validado no ambiente original e no ambiente isolado. Conexão SQL autenticada testada a partir de outro container PostgreSQL cliente na mesma rede.
- Não houve mudança em backend/, frontend/, legado/, sql/ (incluindo migrations e CSVs), evidências AS-IS/TO-BE ou tag baseline-legado.

## Inicialização não destrutiva

Na raiz do repo, usar Docker Compose v2 com suporte a up --wait e Node 20+:

```bash
bash scripts/carga.sh
docker compose ps
docker compose exec -T pgr-postgres pg_isready -h 127.0.0.1 -U pgr_dev -d pgr_teste
```

PowerShell: `./scripts/carga.ps1` (mesmo bootstrap Node). Não executar o gerador de dados para integrar esta baseline; a massa versionada é a fonte original. `docker compose up -d pgr-postgres` sozinho inicia apenas o servidor; o comando carga é a etapa obrigatória de inicialização da base e índices antes de subir a API. Não executar `down -v`, truncate, ou recarga em ambiente existente.

O novo scripts/inicializar-postgres.js compartilha a lógica Linux/macOS/Windows, e:
1. Inicia somente PostgreSQL e aguarda health.
2. Detecta o estado da base e revalida-o dentro da transação protegida por advisory lock (serializa chamadas deste bootstrap). Se outro bootstrap mudar o estado nesse intervalo, falha com instrução de retry.
3. Em schema public vazio, aplica schema.sql e COPY dos 14 CSVs, em uma única transação. Não chama gerar-dados.js. Em base existente, não executa COPY, DML ou truncate.
4. Confere as 14 tabelas esperadas e as contagens individuais (424.425). Estado parcial ou inesperado causa erro/rollback, sem tentativa destrutiva de reparo.
5. Extrai os oito CREATE INDEX da migration 003 aprovada (fonte única), aplica-os se nenhum existente, verifica todas as definições e flags indisvalid/indisready. Se todos já existem corretamente, não os recria. Se parcial ou divergente, falha para análise humana. Não introduz novos índices nem modifica a migration versionada.
6. Commit somente após validações; psql ON_ERROR_STOP e desconexão causam rollback em falha. Não usar simultaneamente com outras operações DDL externas; bootstrap destina-se à massa fixa de integração, não à migração de produção com dados mutáveis.

A etapa original de `TRUNCATE ... RESTART IDENTITY CASCADE` e a geração automática de CSVs foram removidas dos dois wrappers. O arquivo de schema e os CSVs estão intactos; SHA-256 de todos os CSVs confere com a referência do Serjão. Nenhuma sequência foi alterada na base existente. O bootstrap não promete preparar um workload de inserção; o sistema de referência utiliza consultas de leitura.

## Evidências reais

Medição de integridade via script existente `docs/benchmark/to-be/database/integridade.sql`: count, checksum MD5 agregado e ordenado de JSONB de cada linha, 35 constraints e metadados de todas as colunas. A comparação com o snapshot aprovado da issue #3 foi byte a byte. Inventário via indices.sql e comparação de definições (incluindo flags válidas) com o TO-BE aprovado.

| Cenário | Tabelas | Registros | Índices | Dados / constraints / colunas |
|---|---:|---:|---:|---|
| Original antes | 14 | 424.425 | 15 | Igual à baseline |
| Volume novo isolado | 14 | 424.425 | 23 | Igual à baseline |
| Isolado, reaplicação | 14 | 424.425 | 23 | Igual à baseline |
| Isolado, restart | 14 | 424.425 | 23 | Igual à baseline |
| Original, aplicação da migration | 14 | 424.425 | 23 | Igual à baseline |
| Original, reaplicação | 14 | 424.425 | 23 | Igual à baseline |
| Original, restart | 14 | 424.425 | 23 | Igual à baseline |

Os oito índices correspondem exatamente aos aprovados:
- idx_indicador_valor_reuniao
- idx_indicador_valor_planta_periodo
- idx_meta_indicador_planta_indicador_periodo
- idx_plano_acao_reuniao
- idx_piap_reuniao
- idx_dashboard_snapshot_planta_periodo_id
- idx_escalonamento_piap_id
- idx_comentario_entidade

A reaplicação preservou o inventário e o tamanho dos índices em cada ambiente (cmp). O volume original foi mantido tanto na recriação decorrente da configuração de health quanto no restart subsequente. Ambos os health checks retornaram healthy e accepting connections; SQL por DNS pgr-postgres:5432 retornou banco pgr_teste, usuário pgr_dev, versão 16.16 e 23 índices.

### Reprodução isolada

```bash
bash docs/integracao/database/validar.sh /tmp/cr-db-integracao-validacao
```

O script usa override Compose versionado com projeto/volume/contêiner independentes e porta 55440 (loopback), não interfere na base original. Em máquina onde esse projeto não existe, valida a carga inicial do zero; em projeto já existente, reaplica o fluxo sem apagar seu volume. Usa Compose >= 2.24.4 para !override. Não apagar volume para reproduzir. Os dois contêineres de teste criados nesta atividade foram parados após validação e seus volumes mantidos; o PostgreSQL original permanece healthy.

### Comandos executados na base de integração existente

```bash
docker compose config --quiet
docker compose exec -T pgr-postgres psql -X -qAt -v ON_ERROR_STOP=1 -U pgr_dev -d pgr_teste < docs/benchmark/to-be/database/integridade.sql
docker compose exec -T pgr-postgres psql -X -qAt -v ON_ERROR_STOP=1 -U pgr_dev -d pgr_teste < docs/benchmark/to-be/database/indices.sql
bash scripts/carga.sh
# repetir snapshots e comparar com o anterior; depois reaplicar:
bash scripts/carga.sh
docker compose restart pgr-postgres
docker compose up -d --wait --wait-timeout 120 pgr-postgres
docker compose ps
docker compose exec -T pgr-postgres pg_isready -h 127.0.0.1 -U pgr_dev -d pgr_teste
# repetir snapshots e comparar dados e índices; testar conexão autenticada via Docker DNS:
PGPASSWORD="$(docker compose exec -T pgr-postgres printenv POSTGRES_PASSWORD)" docker run --rm --network cr-digital_default -e PGPASSWORD postgres:16-alpine psql -X -v ON_ERROR_STOP=1 -h pgr-postgres -p 5432 -U pgr_dev -d pgr_teste -c 'SELECT current_database(),current_user,version();'
```

Logs, snapshots, SHA-256, ambiente, volumes, health e validação em `evidencias/`. A primeira tentativa de reaplicação falhou porque psql interpretava marcador COPY dentro de bloco condicional inativo (log reaplicacao-tentativa.log). Foi corrigido para gerar o conteúdo COPY apenas no estado vazio, revalidado sob lock. A versão final foi testada em outro volume novo, incluindo reaplicação e restart. Evidências da tentativa inicial e correção foram preservadas, não contabilizadas como validação final.

## Handoff para Serjão

Parâmetros da API em container conectado à rede Docker `cr-digital_default` (configuração atual de backend/compose.yml é compatível):

| Variável | Valor |
|---|---|
| PGR_DOCKER_NETWORK | cr-digital_default |
| PGR_DB_HOST | pgr-postgres |
| PGR_DB_PORT | 5432 |
| PGR_DB_NAME | pgr_teste |
| PGR_DB_USER | pgr_dev |
| PGR_DB_PASSWORD | fornecer a mesma credencial de desenvolvimento configurada no Compose do banco |

Não publicar credenciais nos logs nem usar as de desenvolvimento em produção. A porta 55432 é para clientes no host; usar 5432 entre contêineres. Não usar localhost em um container API. A conexão interna foi validada com cliente PostgreSQL independente, não com a API neste escopo. A API deve ser iniciada somente após `scripts/carga.sh` retornar OK. Nenhum arquivo do Serjão foi modificado.

## Limitações / impedimentos

- PowerShell não está instalado neste Cloud; wrapper PowerShell revisado estaticamente e usa a mesma implementação Node executada via Bash. Não afirmar execução nativa Windows.
- Não executados benchmarks definitivos, regressão HTTP da API, carga concorrente ou falhas simuladas em produção. Health e acesso de rede foram medidos diretamente em PostgreSQL.
- A validação de contagens no bootstrap tem custo de leitura; é operação de inicialização, não de requisição. Checksums completos foram comparados externamente nos testes registrados.
- O índice CREATE INDEX aprovado é transacional e pode bloquear escritas durante aplicação; usar somente o fluxo de integração dedicado antes de iniciar a API.

**Parecer:** PostgreSQL integrado, base original preservada e otimizada, configuração de rede validada. Aguardar revisão Clarinha e aprovação final Tech Lead; sem merge.
