# Validação de cobertura de segurança do runtime — etapa 1

Dudu | Clarinha e Tech Lead | 04/12/2026. Branch investigation/issue-4-runtime-cobertura, base f4f005e. Candidato funcional, Dockerfile, código e PR #12 preservados. Etapa 2 não iniciada.

**Parecer:** cobertura Alpine 3.25 da DB atual do Trivy comprovada e 28/28 achados OS anteriores confirmados pelos secfixes oficiais. Homologação de segurança integral permanece condicionada ao risco de bibliotecas incorporadas ao Node, que não é coberto pela análise de pacote OS. Sem flexibilizar gate.

## Cobertura efetiva

- Trivy 0.77.0, DB schema 2, UpdatedAt 04/12/2026 07:08:40 UTC, válida até 05/12/2026. Novo scan da imagem final sha256:045fe1a09f9c805665ffb7111e2c84acbe79837ff70d6ad860a0bce52485f978 retornou **zero** achados OS, com aviso EOL ainda ausente e repository vazio.
- Não tratamos o aviso como confirmação nem como ausência efetiva de advisories: inspeção somente leitura do BoltDB instalado, por bbolt 1.4.3, volume montado :ro, comprova bucket explícito alpine 3.25 com 12.371 chaves e 825 buckets (estatísticas, não contagem de CVEs). Controle alpine 3.24: 11.951 chaves e 782 buckets.
- Dos pacotes de origem relevantes, DB contém 31 advisories busybox, 119 openssl e 8 zlib, exatamente as quantidades de CVEs registrados nos secfixes das receitas oficiais. Outros: apk-tools 2 e musl 7; cinco origens não têm bucket e também não declaram secfixes nas receitas consultadas. A ausência de dados numa origem não equivale a prova universal de ausência de vulnerabilidades.
- Para as 28 ocorrências anteriores, FixedVersion da DB alpine 3.25 corresponde 28/28 ao secfixes oficial. Isto prova que a base tem conhecimento dos avisos em questão e o zero reportado não se baseia simplesmente em bucket inexistente.
- Fontes oficiais Alpine releases e security tracker consultadas: 3.25 lançada 03/12/2026; tracker web ainda lista 3.24, SecDB 3.25 direta HTTP 403. Obtivemos os APKBUILD oficiais do espelho do aports no commit 543186372fc844828ba9569eff60253161ff6975, branch 3.25-stable, para as dez origens dos 16 pacotes instalados. **16/16 versões correspondentes.**
- Grype 0.122.1 foi avaliado como scanner alternativo; DB oficial grype.anchore.io retornou 403. Não verificada cobertura alternativa, nenhum resultado de scan inventado. Nenhuma alteração de rede ou desabilitação TLS.

## Correção individual e nova exposição

Os pares CVE/pacote anteriores (7 altas, 11 médias, 10 baixas) estão em confirmacao-28-oficial.csv e confirmacao-28-db.csv, com pacote, versão instalada, origem, versão corrigida secfixes 3.25 e FixedVersion DB. Todos coincidem e a versão instalada atende à corrigida. BusyBox/ssl_client 1.38.0-r9, libcrypto3/libssl3 3.5.10-r0, zlib 1.4-r0. Baseline 28 → novo scan OS 0, sem ignore files, supressões ou filtros. Não foram identificados novos achados no OS dentro da cobertura comprovada. Não se pode declarar toda a imagem livre de vulnerabilidades: o scanner não cobre integralmente binários copiados ou dependências embutidas.

## Node: risco residual distinto do OS

- Binário Node 22.23.5 permanece exatamente o mesmo do candidato. process.versions: OpenSSL 3.5.9, zlib 1.3.1-e00f703; process.config confirma node_shared_openssl=false e node_shared_zlib=false. VERSION.dat e zlib.h da tag oficial também registram essas versões; atualização de pacotes Alpine não altera a biblioteca incorporada.
- OpenSSL upstream publicou avisos posteriores ao release Node 22.23.5, incluindo CVE-2026-107494 e CVE-2026-120666, corrigidos no upstream 3.5.10. A versão 3.5.9 incorporada é potencialmente afetada; não comprovado patch/backport correspondente na distribuição Node. O frontend usa HTTP, sem QUIC/TLS próprios, sem exploração testada; isso reduz exposição direta e não elimina o risco. Não declarar correção.
- zlib upstream 1.4 corrige CVE-2026-4738 em infback9. O zlib.gyp do Node não lista essa unidade, indício de não aplicabilidade específica, não prova de cobertura de todos os problemas do fork. O release Node 22.23.5 inclui correção própria CVE-2026-123862 da interface zlib. Nenhuma evidência de atualização para upstream 1.4; avaliar cobertura separada em revisão posterior.
- O fornecedor Node anunciou para 09/12/2026 release de segurança 22.x com gravidade máxima alta. Em 04/12/2026 o anúncio não especifica os CVEs, não presumir quais correções serão incluídas. Recomendo reavaliar versão e advisories após disponibilidade oficial. Não afirmar que todos os itens serão corrigidos.

## Homologação funcional preservada

Candidato f4f005e previamente compilado sem cache (evidência runtime-seguro/docker-build.log), mesma imagem inspecionada e executada. Não reconstruir sem necessidade, nenhum arquivo de implementação alterado nesta etapa. Três serviços operacionais em rede Docker isolada existente, health 200, usuário não root e ausência npm/npx/tar do npm. Angular 22.3.2, CLI 22.3.0, TypeScript 6.0.3; npm audit completo e produção zero. Onze testes passaram em 11,5s, cinco PNG idênticos aos do candidato. Comandos do avaliador inalterados, nenhum benchmark.

## Reprodutibilidade

- Inspeção DB: código trivy-db-inspect.go e trivy-db-origens.go compilados em imagem golang:1.25-bookworm com go.etcd.io/bbolt v1.4.3, CGO_ENABLED=0, binário scratch, volume npm-global-trivy-cache montado /db:ro; argumentos /db/db/trivy.db. Logs dos builds e saída preservados. Não modificar ou fabricar DB.
- Receitas: git ls-remote https://github.com/alpinelinux/aports.git refs/heads/3.25-stable; recuperar raw.githubusercontent.com/alpinelinux/aports/<commit>/main/<origem>/APKBUILD. Inventário via /lib/apk/db/installed; relacionar origem e comparar secfixes com CVE, FixedVersion da DB e versões do contêiner.
- Scan: docker save cr-digital-runtime-seguro-frontend e trivy image --input archive --skip-db-update --scanners vuln --format json, DB vigente, sem filtro. Teste: FRONTEND_URL=http://localhost:4205 CHROMIUM_PATH=/usr/bin/chromium EVIDENCE_DIR=/tmp/runtime-cobertura npm test.

## Gate

Cobertura OS e correção 28/28 comprovadas. Gate integral não aprovado por Dudu: risco Node embutido não resolvido, builder npm vulnerável conhecido e fora da etapa autorizada. Preservar candidato e aguardar revisão da Clarinha e decisão Tech Lead; **não iniciar etapa 2, não incorporar ao PR #12, não realizar merge.** Fontes, versões e riscos no arquivo fontes-oficiais.md.
