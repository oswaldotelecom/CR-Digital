# Homologação integral Docker e auditoria NPM — PR #12 / issue #4

Dudu | Clarinha e Tech Lead | 04/12/2026. Branch `feat/issue-4-frontend-integracao`, develop `34e1f728be5b490897e3f19d589feb1acf24d09e` (PRs #11 e #13). Sincronização local via merge de develop **na branch de trabalho**; nenhum merge do PR para develop.

## Auditoria de dependências (gate pendente)

| Auditoria | Moderadas | Altas | Total |
|---|---:|---:|---:|
| Antes | 10 | 1 | 11 |
| Depois de npm audit fix (sem force) | 10 | 1 | 11 |
| Depois, omitindo dev | 0 | 0 | 0 |

`npm audit fix` retornou 1, sem atualizar versões das dependências (somente normalizou o nome do projeto no lockfile). O NPM sugere atualização incompatível do Angular CLI 20.3.43 para 22.3.0 para a cadeia de dependências. Glob, minimatch e tar são parte dessa cadeia de desenvolvimento. Não foi utilizado --force nem override de versões incompatíveis. A auditoria somente de produção retornou zero, o que não elimina o risco na cadeia de build nem representa correção das 11 ocorrências. Impedimento comunicado previamente ao Tech Lead e Clarinha na [issue #4](https://github.com/oswaldotelecom/CR-Digital/issues/4#issuecomment-7405187475). Aguardar autorização para eventual migração de versão major; não afirmar que as vulnerabilidades foram corrigidas.

Evidências: `npm-audit-antes.json`, `npm-audit-fix.log`, `npm-audit-depois.json`, `npm-audit-producao.json`, `npm-exit.txt`, `npm-arvore.txt`. JSON e log são saídas reais do npm. Os arquivos stderr vazios indicam ausência de erro de transporte na auditoria.

## Homologação 100% Docker — aprovada funcionalmente

- PostgreSQL 16.16 (pgr-postgres): bootstrap aprovado de Cleitinho, 14 tabelas, 424.425 registros e oito índices aprovados na base pgr_teste.
- API ASP.NET Core/.NET 10.0.15 (backend-backend-1): build e runtime do Dockerfile aprovado de Serjão, usando a alternativa documentada de imagens Debian com tarballs Microsoft oficiais, verificados por SHA-512, SDK 10.0.404; restore com CA confiável via secret. Contêiner healthy.
- Frontend Angular (frontend-frontend-1): imagem construída do Dockerfile do PR #12 com CA de sessão via secret, sem desativar TLS. Contêiner ativo, porta publicada 4202.
- Rede compartilhada `cr-digital_default`: frontend usa `API_TARGET=http://backend:3300`; API usa `pgr-postgres:5432` e banco `pgr_teste`. Consulta health do frontend ao backend por DNS interno HTTP 200. API host anterior na porta 3301 encerrada; não usada na homologação. Porta 3303 publicada apenas para diagnóstico independente.
- 11/11 testes Playwright aprovados, 10,8 s de duração da suíte. Cinco telas reais, gráficos, KPIs, filtros, navegação, sete abas, detalhes, viewport móvel, estados vazio/erro/retry/404. Não houve regressão funcional nos cenários exercitados. A interceptação HTTP 500 é exclusivamente um teste automatizado de resiliência.
- Não foram executados benchmarks definitivos. Tempos individuais em `telas/metricas.jsonl` são telemetria incidental da suíte existente, não comparação de desempenho.
- Nenhum design, componente, contrato, arquivo de backend, script de carga ou modelo de dados alterado por esta atividade. Evidências anteriores preservadas.

## Comandos reproduzíveis
Na raiz do repositório, em ambiente de desenvolvimento com Docker Compose e Node disponíveis (sem produção):
```sh
git fetch origin develop:refs/remotes/origin/develop
git merge --no-edit origin/develop  # na branch do PR, jamais na develop
cd frontend
npm audit --json
npm audit fix
npm audit --json
npm audit --omit=dev --json
cd ..
bash scripts/carga.sh
bash backend/build-dotnet-bases.sh
DOTNET_SDK_IMAGE=cr-digital/dotnet-sdk:10.0.404 DOTNET_ASPNET_IMAGE=cr-digital/aspnet:10.0.15 CR_BUILD_CA_FILE=/etc/ssl/certs/ca-certificates.crt docker compose -f backend/compose.yml -f backend/compose.build-ca.yml build
CR_API_PORT=3303 PGR_DB_NAME=pgr_teste DOTNET_SDK_IMAGE=cr-digital/dotnet-sdk:10.0.404 DOTNET_ASPNET_IMAGE=cr-digital/aspnet:10.0.15 docker compose -f backend/compose.yml up -d --no-build --wait --wait-timeout 60
docker build --secret id=proxy_ca,src="$CODEX_PROXY_CERT" -t frontend-frontend frontend
CR_FRONTEND_PORT=4202 API_TARGET=http://backend:3300 docker compose -f frontend/compose.yml up -d --no-build --force-recreate
docker ps
curl -fsS http://localhost:4202/health
cd frontend
FRONTEND_URL=http://localhost:4202 CHROMIUM_PATH=/usr/bin/chromium EVIDENCE_DIR=/tmp/homologacao-pr12 npm test
```
Em ambiente sem CA corporativa, omitir secret opcional conforme documentação do frontend. O pacote de runtime Microsoft é fixado e verificado pelo script do backend. Nesta execução, npm usou cache provisionado em /workspace/.cr-digital-tools/npm-cache.

## Critérios de aceite
- [ ] Onze vulnerabilidades corrigidas — bloqueado por atualização incompatível; decisão pendente.
- [x] Três contêineres operacionais simultaneamente.
- [x] Onze testes aprovados.
- [x] Cinco telas funcionais.
- [x] Nenhuma regressão funcional identificada nos cenários da suíte.
- [x] Evidências de homologação registradas.
- [x] Atualização na branch do PR #12.

Evidências adicionais: `rede-e-servicos.log`, `postgres-bootstrap.log`, `postgres-validacao.txt`, logs de builds, `testes.log` e cinco novas capturas reais em `telas/`. Gate final: revisão da Clarinha e decisão do Tech Lead sobre a correção NPM incompatível. Não realizar merge.
