# Investigação do npm global — Issue #4 / PR #12

Dudu | Clarinha e Tech Lead | 04/12/2026. Branch isolada investigation/issue-4-npm-global, base Angular 22 homologada 73dcb7edf04c6b631a8658b192036d2466d6c462.

**Parecer: impedimento de fornecedor; nenhum candidato compatível comprovadamente seguro identificado.** Nenhuma alternativa ou atualização global adotada, conforme gate do Tech Lead. Código, Dockerfile, lockfile, documentação de execução e branches funcionais preservados.

## Diagnóstico raiz e alternativas

O builder Node v22.23.5 usa npm 10.9.9, cujo pacote publicado contém tar 7.5.22 bundled. Consumidores incluem pacote, node-gyp, cacache e libnpmdiff; cadeia registrada por npm ls -g tar --all e npm explain tar em global-atual.txt. Isto é distinto do grafo Angular. A auditoria independente do npm publicado confirma tar com intervalo agregado vulnerável <=8.0.1. A série tar 7 disponível termina em 7.5.24; há avisos que abrangem todas as versões inferiores a 8.0.0 e 8.0.2. O tar 8.1.2 requer Node >=22, mas a interface anterior usada por consumidores stream é incompatível conforme teste da etapa tar-pr12. Não editar internamente o npm, nem forçar dependência.

| npm publicado | Node engines | tar declarado | tar real bundled | Audit da distribuição isolada |
|---|---|---|---|---:|
| 10.9.9 (atual) | linha 10 | ^7.5.22 | 7.5.22 | 42 |
| 10.9.11 (next-10) | ^18.17.0 ou >=20.5.0 | ^7.5.22 | 7.5.22 | 42 |
| 11.21.3 (next-11) | ^20.17.0 ou >=22.9.0 | ^7.5.22 | 7.5.22 | 20 |
| 12.2.3 (latest estável) | ^22.22.2 ou ^24.15.0 ou >=26.0.0 | ^7.5.22 | 7.5.22 | 13 |

Audit de manifest temporário com npm@versão como dependência direta; lock inclui tar bundled (inBundle=true), confirmado adicionalmente por leitura do tarball oficial. Não equivale ao audit do projeto. Evidências bundle-*.txt, audit-npm-*.json, lock-*.log, npm-*.json. A atualização de npm para 12.2.3 reduziria contagens, mas não eliminaria tar, logo não foi adotada. Não se afirma que toda versão histórica do npm foi instalada; as linhas atuais compatíveis avaliadas não atingem o critério.

| Imagem Node avaliada | Node real | npm real | tar global | Compatível Angular 22 |
|---|---|---|---|---|
| node:22-alpine3.24 | 22.23.5 | 10.9.9 | 7.5.22 | Sim |
| node:24-alpine3.24 | 24.23.0 | 11.21.3 | 7.5.22 | Sim |
| node:26-alpine3.24 | 26.14.0 | 11.21.3 | 7.5.22 | Sim |

Angular CLI 22.3.0 exige Node ^22.22.3, ^24.15.0 ou >=26.0.0 e TypeScript >=6.0 <6.1. Os três Node oficiais foram inspecionados em contêineres descartáveis. Nenhum elimina tar. Sem force, overrides ou alteração interna do npm. Impedimento previamente comunicado na [issue #4](https://github.com/oswaldotelecom/CR-Digital/issues/4#issuecomment-7406041741).

## Segurança da versão preservada

Instalação limpa em diretório temporário por git archive da referência, sem node_modules nem cache npm prévio: npm ci e build aprovados. Auditoria completa e produção do projeto **0/0**, códigos 0, Angular 22.3.2, CLI 22.3.0 e TypeScript 6.0.3 preservados. O builder reconstruído continua com npm 10.9.9 e tar 7.5.22; runtime sem npm/npx/node_modules/tar, uid 1000.

Trivy 0.77.0: imagem pública oficial; DB atualizada via GHCR com CA confiável temporária (mirror padrão negado, GHCR inicial falhou por CA desconhecida, retry com CA bem-sucedido). Sem desabilitar TLS ou filtro de severidade. Scans independentes de archives Docker, --scanners vuln; --skip-db-update somente para reutilizar o mesmo DB recém-baixado. Códigos 0 significam execução bem-sucedida, não zero achados.

| Imagem / classe | Baixas | Médias | Altas | Críticas | Total |
|---|---:|---:|---:|---:|---:|
| Runtime limpo — Alpine OS | 10 | 11 | 7 | 0 | 28 |
| Builder limpo — Alpine OS | 10 | 11 | 7 | 0 | 28 |
| Builder limpo — Node packages | 1 | 14 | 30 | 1 | 46 |

Builder total: 74 achados, incluindo 20 atribuídos a tar 7.5.22. Runtime: 28, sem pacote tar NPM localizado. Pacotes OS detectados: busybox, busybox-binsh, libcrypto3, libssl3, ssl_client, zlib. Trivy indica versões corrigidas para esses achados de OS; não foram aplicadas mudanças fora do gate. Relatórios JSON brutos preservados. O audit do projeto não cobre ferramenta global ou OS; o Trivy tem alcance próprio e não garante inventário de todo binário copiado. Audits e scanner contam ocorrências de formas distintas.

## Homologação limpa

Frontend e API reconstruídos com --no-cache usando Dockerfiles preservados e bases aprovadas. PostgreSQL criado com volume novo e bootstrap oficial: 14 tabelas, 424.425 registros, 8 índices. Os três contêineres isolados operaram na rede cr-digital-db-integracao-final_default; frontend porta 4204, API 3304, PostgreSQL 55440. Health frontend → backend interno 200, backend .NET 10.0.15; não houve API no host. A primeira tentativa de startup falhou por falta de espaço causada por artefatos e DB Trivy expandido. Recuperados diretório descartável próprio e cache Docker não utilizado, preservados imagens/contêineres/volumes funcionais. A inicialização repetida e testes passaram **11/11 (11,8 s)**. Cinco PNG idênticos byte a byte à referência Angular 22 (SHA-256), sem regressão nos cenários. Sem benchmark definitivo.

## Reprodução

A partir de 73dcb7e, comandos de instalação comuns (npm ci e npm run build) inalterados. Nenhuma nova configuração exigida pelo produto; as opções abaixo apenas isolam a homologação numa máquina já ocupada, CA secret é procedimento Cloud já documentado.

```sh
cd frontend
npm ci
npm run build
npm audit --json
npm audit --omit=dev --json
cd ..
COMPOSE_PROJECT_NAME=cr-digital-db-integracao-final PGR_COMPOSE_OVERRIDE="$PWD/docs/integracao/database/compose.isolado.yml" bash scripts/carga.sh
PGR_DOCKER_NETWORK=cr-digital-db-integracao-final_default CR_API_PORT=3304 DOTNET_SDK_IMAGE=cr-digital/dotnet-sdk:10.0.404 DOTNET_ASPNET_IMAGE=cr-digital/aspnet:10.0.15 CR_BUILD_CA_FILE=/etc/ssl/certs/ca-certificates.crt docker compose -p npm-global-backend -f backend/compose.yml -f backend/compose.build-ca.yml build --no-cache
PGR_DOCKER_NETWORK=cr-digital-db-integracao-final_default CR_API_PORT=3304 DOTNET_SDK_IMAGE=cr-digital/dotnet-sdk:10.0.404 DOTNET_ASPNET_IMAGE=cr-digital/aspnet:10.0.15 docker compose -p npm-global-backend -f backend/compose.yml up -d --no-build --wait --wait-timeout 60
docker build --no-cache --secret id=proxy_ca,src="$CODEX_PROXY_CERT" -t npm-global-frontend-frontend frontend
PGR_DOCKER_NETWORK=cr-digital-db-integracao-final_default CR_FRONTEND_PORT=4204 API_TARGET=http://backend:3300 docker compose -p npm-global-frontend -f frontend/compose.yml up -d --no-build
cd frontend
FRONTEND_URL=http://localhost:4204 CHROMIUM_PATH=/usr/bin/chromium EVIDENCE_DIR=/tmp/npm-global-validacao npm test
```

Bases .NET alternativas de Serjão já construídas e verificadas SHA-512. --no-cache desabilita cache de passos de build das aplicações, não obriga baixar novamente bases; PostgreSQL oficial com volume novo. Para auditoria independente: npm pack npm@12.2.3 em diretório temporário, leia package/node_modules/tar/package.json no archive, crie manifest privado com npm@12.2.3 exato, npm install --package-lock-only --ignore-scripts e npm audit --json. Para scan: trivy image --input arquivo-docker-save.tar --scanners vuln --format json, DB atualizada e CA confiável, sem ignore files. Não instalar versão global que não atenda ao gate.

## Aceite

- [ ] Npm global corrigido: bloqueado.
- [x] Auditorias do projeto completa e produção zero.
- [ ] Imagens sem vulnerabilidades: Trivy confirmou achados.
- [x] Angular preservado, três contêineres, 11 testes, cinco telas, sem regressão nos cenários.
- [x] Comandos de instalação/execução preservados e instalação limpa funcional.
- [x] Nenhuma nova configuração exigida dos avaliadores pela versão preservada.
- [x] Evidências publicadas.

Recomendação: aguardar versão oficial compatível do npm que elimine tar vulnerável e demais achados, ou obter aprovação específica para avaliar ferramenta de build alternativa. Avaliar atualizações de OS em escopo aprovado. Runtime sem npm permanece mitigação, não cura do builder. Não incorporar ao PR #12 nem realizar merge antes de revisão.
