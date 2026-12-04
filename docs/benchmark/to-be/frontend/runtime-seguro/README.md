# Runtime Docker — correção dos componentes OS (issue #4 / PR #12)

Dudu | Clarinha e Tech Lead | 04/12/2026. Branch isolada investigation/issue-4-runtime-seguro, base 73dcb7e. Investigação anterior 0eab9d1 preservada. Somente frontend/Dockerfile alterado; sem mudança do npm global de build, Angular, design, backend, banco, contratos ou agentes.

## Diagnóstico e risco contextual

As 28 ocorrências anteriores correspondem a pares CVE/pacote reportados pelo Trivy, não 28 CVEs distintos. Cada item com CVE, componente, versão instalada, gravidade, versão corrigida, título e avaliação de exposição consta em diagnostico-individual.csv. Relatório original de 0eab9d1 reproduzido em trivy-antes.json. A exposição direta é reduzida: server.cjs serve HTTP e encaminha GETs via node:http, não inicia BusyBox httpd, OpenRC ou comandos shell; as bibliotecas libssl3/libcrypto3 do OS não são vinculadas dinamicamente ao binário Node observado, e o proxy não utiliza QUIC/TLS. A zlib do OS não aparece nas dependências dinâmicas. Isso não garante impossibilidade de exploração indireta, nem substitui atualização. Nenhuma tentativa de exploração foi realizada.

| Pacote | Antes | Depois | Maior versão corrigida indicada para os achados |
|---|---|---|---|
| busybox | 1.37.0-r31 | 1.38.0-r9 | 1.37.0-r32 |
| busybox-binsh | 1.37.0-r31 | 1.38.0-r9 | 1.37.0-r32 |
| ssl_client | 1.37.0-r31 | 1.38.0-r9 | 1.37.0-r32 |
| libcrypto3 | 3.5.9-r0 | 3.5.10-r0 | 3.5.10-r0 |
| libssl3 | 3.5.9-r0 | 3.5.10-r0 | 3.5.10-r0 |
| zlib | 1.3.2-r1 | 1.4-r0 | 1.4-r0 |

Foram verificadas as versões efetivamente presentes na imagem final com apk info -v. comparacao-pacotes.csv aplica apk version -t para cada par CVE/pacote comparado à correção informada pelo relatório anterior: **28/28 versões iguais ou superiores às corrigidas**. As sete altas atendem ao critério de versão. Nenhum pacote foi simplesmente removido ou ocultado do inventário para zerar o scan.

## Alternativas oficiais

| Alternativa | Altas | Médias | Baixas | Total | Avaliação |
|---|---:|---:|---:|---:|---|
| Runtime Alpine 3.24.4 anterior | 7 | 11 | 10 | 28 | Vulnerável |
| Alpine 3.23 (base) | 7 | 11 | 10 | 28 | Não oferece melhoria |
| Distroless Node 22 Debian 13 nonroot (base) | 2 | 36 | 19 | 57 | Menos altas, mais achados; troca de libc |
| Alpine 3.25.0 (base) | 0 | 0 | 0 | 0 | Selecionada: versões corrigidas reais |
| Alpine 3.25.0 (runtime final) | 0 | 0 | 0 | 0 | Homologada nos testes, ressalva cobertura |

Alpine 3.24: apk update do repositório oficial dl-cdn.alpinelinux.org retornou 403 no ambiente Cloud; 3.24.5 não existe na consulta de manifest. Solicitação de liberação restrita do host não concluiu a confirmação, nenhuma configuração de rede foi alterada. Não contornamos a política de rede. Debian trixie-slim foi consultado (apt oferece libssl3t64 3.5.10-1~deb13u1), mas migrar runtime para glibc exigiria mudança maior e a base distroless tinha 57 achados, 44 sem fix informado. Alpine latest revelou 3.25.0 oficial, com seis versões corrigidas. Verificação do tag explícito 3.25.0 confirmou o mesmo digest. Escolha mantém musl 1.2.6 (r3 → r7), Node 22.23.5 e arquitetura atual; dependências dinâmicas e saúde validadas. Não utiliza acesso APK em build, nem exige configuração nova.

## Alteração Dockerfile e reprodução

Runtime fixado em alpine:3.25.0@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc. Builder tag Node 22 Alpine 3.24 recebe somente fixação do digest já utilizado (1314fb30...), sem atualizar suas dependências ou npm global. Mesmo Node executável, bibliotecas C++/GCC, CA, bundle e server.cjs copiados. Nenhuma modificação do pacote npm ou da imagem de build além da fixação de referência. Runtime uid 1000, npm/npx/node_modules/tar ausentes; não há supressões, ignore files ou filtros de severidade.

Build Docker --no-cache aprovado, teste em projeto Compose isolado na porta 4205, rede do stack de validação existente com API e PostgreSQL. Os comandos do avaliador permanecem os mesmos; portas/nome/rede abaixo são somente para evitar sobreposição na homologação. CA secret continua opcional conforme documentação prévia.
```sh
cd frontend
npm ci
npm audit --json
npm audit --omit=dev --json
cd ..
docker build --no-cache --secret id=proxy_ca,src="$CODEX_PROXY_CERT" -t cr-digital-runtime-seguro-frontend frontend
PGR_DOCKER_NETWORK=cr-digital-db-integracao-final_default CR_FRONTEND_PORT=4205 API_TARGET=http://backend:3300 docker compose -p cr-digital-runtime-seguro -f frontend/compose.yml up -d --no-build
curl -fsS http://localhost:4205/health
cd frontend
FRONTEND_URL=http://localhost:4205 CHROMIUM_PATH=/usr/bin/chromium EVIDENCE_DIR=/tmp/runtime-seguro npm test
```

## Trivy: resultado observado e ressalva de cobertura

Trivy 0.77.0, base DB schema 2 atualizada 2026-12-04T07:08:40Z, baixada 08:33:55Z, próxima atualização 05/12/2026. Comando de atualização executado antes da rodada, DB não vencida. Análise vulnerability em archives Docker com mesma DB, sem ignorar achados; scan final às 08:54 UTC. Trivy identificou Alpine 3.25.0 e registrou zero achados, mas alertou que a versão 3.25 não consta na lista EOL e mostrou repository vazio. **Não se pode garantir cobertura integral de avisos para a nova série nesta DB.** Por isso, zero observado no scanner é confirmado adicionalmente por comparação individual das versões que corrigem todos os 28 achados conhecidos anteriores. Recomenda-se repetir scan quando a base da ferramenta tiver cobertura formal da série 3.25; não declarar imagem universalmente livre de vulnerabilidades.

A inspeção de Node mostra OpenSSL integrado 3.5.9 e zlib integrado 1.3.1-e00f703, não os pacotes do OS corrigidos. O scanner OS não garante cobertura de biblioteca estática integrada ao binário Node ou bibliotecas C++/GCC copiadas; risco de Node/toolchain fica fora desta etapa e deve ser avaliado separadamente. O npm global do builder continua fora do escopo, sem afirmar correção.

## Homologação e comparação

Angular 22.3.2, CLI/build 22.3.0, TypeScript 6.0.3 permanecem; npm audit completo e produção 0/0, exit 0. Três contêineres da topologia nova operacionais simultaneamente e health HTTP 200. PostgreSQL e API preexistentes, sem alterações. **11/11 testes aprovados (11,7 s)**; cinco capturas PNG idênticas byte a byte à referência 73dcb7e, hashes em comparacao-telas.txt. Sem regressão identificada nos cenários. Sem benchmarks definitivos.

| Imagem | Tamanho informado pelo daemon |
|---|---:|
| Anterior | 144.613.637 bytes |
| Corrigida | 144.821.274 bytes |

Aumento de 207.637 bytes (~0,14%), não constitui benchmark de desempenho.

## Aceite e recomendação
- [x] Zero ocorrências identificadas pelo Trivy no runtime, **ressalva de cobertura 3.25**; 28/28 versões corrigidas.
- [x] Auditorias projeto e produção zeradas.
- [x] Angular e CLI preservados.
- [x] 11 testes, cinco telas, três contêineres.
- [x] Usuário não root; npm, npx e tar npm ausentes.
- [x] Sem regressão identificada e procedimento do avaliador inalterado.
- [x] Evidências publicadas.

Recomenda-se Alpine 3.25.0 pinado para revisão, condicionando aceite de segurança integral à avaliação explícita da cobertura Trivy e risco residual do binário Node. Não incorporar ao PR #12 antes de autorização; sem merge.
