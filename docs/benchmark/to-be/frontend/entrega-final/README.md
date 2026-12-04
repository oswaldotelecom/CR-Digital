# Parecer técnico consolidado — frontend CR Digital

**Dudu | Destinatários: Clarinha e Tech Lead | 04/12/2026 | Issue #4 / PR #12**

Candidato para homologação funcional e revisão final, **não autorização de merge**. O Tech Lead encerrou as investigações de segurança e considerou satisfatório o nível alcançado para o escopo do desafio, condicionando a entrega ao registro das limitações. As conclusões históricas e os impedimentos permanecem preservados. Não se afirma certificação de segurança integral.

## Referências e versões definitivas

- Base integrada: develop `34e1f72` (PRs #11 e #13); PR #12 originalmente `1168a61`.
- Candidato Angular `73dcb7e`; investigação npm global `0eab9d1`; runtime funcional `f4f005e`; comprovação de cobertura `bd7243e`. Commits originais mantidos nas branches de investigação e reaplicados no PR #12 sem alterar o código homologado. Referência de implementação no PR: `887226e`; evidência de cobertura `1d390c3`. O commit desta consolidação é o candidato documental final.
- Angular 22.3.2; CLI/build 22.3.0; TypeScript 6.0.3. Node compatível ^22.22.3, ^24.15.0 ou >=26; host homologado 24.22.3.
- Builder: `node:22-alpine3.24@sha256:1314fb30ec37592d5845e5a160d522c0e680972aa534549940b8d73bde88481a`, Node 22.23.5, npm 10.9.9, tar global 7.5.22.
- Runtime: `alpine:3.25.0@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc`; executável Node 22.23.5; UID 1000; sem npm, npx ou tar do npm. Imagem homologada `sha256:045fe1a09f9c805665ffb7111e2c84acbe79837ff70d6ad860a0bce52485f978`.
- Integração validada com PostgreSQL 16.16 (postgres:16-alpine, oito índices de performance) e API ASP.NET .NET 10.0.15 (SDK 10.0.404 no build alternativo oficial documentado pelo backend). Versões observadas, não mudança nas bases de responsabilidade dos demais integrantes.

## Histórico de segurança e evidências

| Etapa | Resultado comprovado | Evidência |
|---|---|---|
| Angular 20 / npm audit fix sem force | 11 achados remanescentes (10 moderados, 1 alto); produção zero | [Homologação anterior](../homologacao-pr12/) |
| Override tar 7.5.24 → 8.1.2 | Alta removida no audit experimental, mas API stream incompatível; alteração revertida | [tar-pr12](../tar-pr12/README.md) |
| Migração coordenada Angular 22 | Cadeia vulnerável substituída; npm ci/build aprovados; auditorias projeto e produção zero | [Angular seguro](../angular-seguro/README.md) |
| npm global / builder | Alternativas npm 10.9.11, 11.21.3 e 12.2.3 ainda incluem tar 7.5.22; nenhuma atualização incompatível aplicada | [npm global](../npm-global/README.md) |
| Runtime Alpine 3.24.4 → 3.25.0 | 28 achados de OS tratados (7 altas, 11 médias, 10 baixas); zero no scan OS posterior; 28/28 confirmações pelas versões corrigidas oficiais | [Runtime](../runtime-seguro/README.md), [cobertura](../runtime-cobertura/README.md) |

### Auditorias por ambiente (04/12/2026)

| Escopo | Resultado |
|---|---|
| Projeto npm completo | 0: [JSON](../runtime-cobertura/audit-projeto.json) |
| Dependências npm de produção | 0: [JSON](../runtime-cobertura/audit-producao.json) |
| Builder anterior, preservado | Trivy 0.77.0: 74 ocorrências (28 OS, 46 pacotes Node, 20 destas atribuídas a tar global); não corrigidas nesta entrega. [JSON](../npm-global/trivy-builder-clean.json) |
| Runtime anterior | 28 ocorrências OS: [JSON](../runtime-seguro/trivy-antes.json) |
| Runtime candidato | 0 achados OS detectados: [JSON](../runtime-cobertura/trivy-runtime.json), [log](../runtime-cobertura/trivy-runtime.log) |

Contagens de scanners e npm representam escopos diferentes e não devem ser somadas. Imagem final: 144.821.274 bytes versus 144.613.637 bytes da anterior (inventário Docker, não benchmark). Sem supressões ou filtros de severidade.

### Limitações e riscos residuais explícitos

- Trivy 0.77.0, DB schema 2 atualizada em 04/12/2026 07:08:40 UTC: Alpine 3.25 apresenta advertência de metadados EOL ausentes e repositório vazio. A inspeção da DB comprovou bucket específico 3.25, as 28 correspondências de FixedVersion com secfixes oficiais e as 16 versões APK iguais às receitas oficiais consultadas. Isso comprova cobertura dos achados conhecidos, **não cobertura universal**. Tracker web Alpine ainda não listava 3.25; acesso direto à SecDB e download DB Grype retornaram HTTP 403. Não houve validação independente por segundo scanner. [Comparação individual](../runtime-cobertura/confirmacao-28-oficial.csv), [comparação DB](../runtime-cobertura/confirmacao-28-db.csv), [fontes](../runtime-cobertura/fontes-oficiais.md).
- OpenSSL 3.5.9 e zlib 1.3.1-e00f703 incorporados ao binário Node não são atualizados pelos pacotes Alpine. Os avisos posteriores de OpenSSL registrados na investigação permanecem potencialmente aplicáveis, sem comprovação de backport; a análise específica do zlib não comprova cobertura geral. A aplicação serve HTTP e não usa TLS/QUIC próprios; isso não elimina o risco. O scan OS zero não certifica o binário Node.
- npm global do builder permanece vulnerável (tar 7.5.22). Sua ausência no runtime reduz exposição, mas não corrige a cadeia de compilação. A etapa pnpm/alternativas de bootstrap não foi iniciada. Nenhuma investigação adicional nesta consolidação.
- A aceitação de risco para o desafio pelo Tech Lead não equivale a comprovação de correção desses riscos. Recomenda-se acompanhar releases oficiais em etapa futura autorizada, sem condicionar este fechamento documental a novos experimentos.

## Homologação funcional

Build limpo e instalação limpa previamente executados: [npm ci](../npm-global/clean-host-ci.log), [build Docker runtime](../runtime-seguro/docker-build.log), [comparação visual](../runtime-cobertura/comparacao-telas.txt). Cinco capturas reais do candidato, idênticas às da homologação anterior:

[Dashboard](../runtime-cobertura/telas/dashboard.png) · [Reuniões](../runtime-cobertura/telas/reunioes.png) · [Resumo](../runtime-cobertura/telas/resumo.png) · [PIAPS](../runtime-cobertura/telas/piaps.png) · [Escalonamentos](../runtime-cobertura/telas/escalonamentos.png).

Reexecução nesta entrega (sem reconstrução, mesma imagem homologada): [11/11 testes](testes.log), [três contêineres ativos na mesma rede e health OK](servicos.txt). Os cenários abrangem as cinco telas, filtros, gráficos, quatro KPIs, navegação, abas, erros/retry, viewport móvel e método GET. Nenhuma regressão identificada nos cenários testados. Não houve benchmark definitivo, alterações de design, backend, banco ou legado.

## Execução dos avaliadores

O [README frontend](../../../../../frontend/README.md) consolida as instruções de execução, build e testes. Na raiz, com Docker/Compose v2 e Node 20+ (bootstrap do banco):
```sh
bash scripts/carga.sh
docker compose -f backend/compose.yml up --build -d --wait --wait-timeout 60
docker compose -f frontend/compose.yml up --build -d
curl -fsS http://localhost:4200/health
```
Abra http://localhost:4200. No Windows, utilize scripts/carga.ps1. O bootstrap oficial utiliza a massa versionada e os índices aprovados, sem regenerar dados. A API e o frontend comunicam-se por DNS interno Docker. Não é necessária instalação global de Angular CLI ou SDK .NET para a execução Docker. Para os testes locais opcionais, use Node compatível com Angular 22, `cd frontend; npm ci; npx playwright install chromium; npm test` com o ambiente ativo. Em caso de impedimento de registry da Microsoft, consulte o procedimento alternativo já documentado pelo backend; não desabilite TLS.

## Checklist e recomendação

- [x] Angular 22 preservado; 11 ocorrências iniciais da cadeia do projeto tratadas.
- [x] 28 achados OS anteriores tratados individualmente; auditorias, cobertura e limites documentados.
- [ ] Correção integral do npm global e dos riscos embutidos no Node: não comprovada, risco residual explicitado.
- [x] Onze testes, cinco telas e três contêineres validados.
- [x] Documentação, execução reproduzível e evidências consolidadas.
- [x] Candidato preparado para PR #12, sem merge nem encerramento da issue.

**Recomendação:** encaminhar a versão candidata para revisão da Clarinha e homologação final do Tech Lead no escopo do desafio, com os riscos residuais acima registrados. Não recomendar como imagem certificada livre de vulnerabilidades. Aguardar autorização expressa para merge.
