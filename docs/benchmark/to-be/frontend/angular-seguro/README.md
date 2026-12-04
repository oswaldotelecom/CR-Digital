# Investigação e homologação Angular CLI — Issue #4 / PR #12

Dudu | Clarinha e Tech Lead | 04/12/2026. Base funcional isolada: `1168a612a27646ba9916c550ce1579357b24673a`. Branch `investigation/issue-4-angular-seguro`. PR #12 e seu contêiner originais preservados; candidato independente na porta 4203, mesmo backend e banco homologados. Nenhum merge realizado.

## Parecer técnico
Recomendo o candidato Angular 22.3.2 / CLI 22.3.0 para revisão, pois a causa da cadeia vulnerável de dependências do CLI foi removida pelo fornecedor: a versão 22 não depende mais de pacote, e tar deixou de existir na árvore do projeto. Não foram aplicados overrides, force ou supressões de auditoria. A imagem de runtime independente não incorpora o npm global vulnerável; há ressalva quanto ao npm da etapa de build, discutida abaixo. A substituição do PR #12 depende de aprovação expressa.

## Versões e matriz de compatibilidade

| Linha | Framework / compiler-cli | CLI / build | TypeScript permitido | Node conforme engines | Auditoria completa |
|---|---|---|---|---|---:|
| 20 — atual | 20.3.36 | 20.3.43 | >=5.8 <6.0 (instalado 5.9.3) | ^20.19.0, ^22.12.0, >=24.0.0 | 11 |
| 21 — avaliada em lock temporário | 21.2.27 | 21.2.31 | >=5.9 <6.0 (5.9.3) | ^20.19.0, ^22.12.0, >=24.0.0 | 11 |
| 22 — candidata | 22.3.2 | 22.3.0 | >=6.0 <6.1 (instalado 6.0.3) | ^22.22.3, ^24.15.0, >=26.0.0 | **0** |

Fonte: metadados oficiais do registry npm, `*-tags.json`, `cli-*.json`, `core-*.json`, `compiler-cli-*.json`, `build-*.json`. 20.3.43 e 21.2.31 são os tags LTS atuais observados. Ambas dependem de pacote 21.5.1, cuja cadeia mantém as ocorrências. Linha 21 testada em cópia temporária de manifest/lock com versões coordenadas, apenas auditoria, sem build por não atingir critério. Linha 22 latest estável observada, não prerelease; versões framework/compiler-cli coincidentes e CLI/build coincidentes, peers satisfeitos. Node host 24.22.3, Docker 22.23.5 e npm host 11.19.1 / builder 10.9.9 são compatíveis com engines. RxJS e tslib mantidos declarados; TypeScript 6.0.3 dentro do peer range.

## Auditorias e alterações

| Estado | Moderadas | Altas | Críticas | Total | Produção |
|---|---:|---:|---:|---:|---:|
| 20 | 10 | 1 | 0 | 11 | 0 |
| 21 (temporário) | 10 | 1 | 0 | 11 | não executada |
| 22, final | 0 | 0 | 0 | 0 | 0 |

Auditorias reais JSON, códigos de saída finais 0, npm ci local e Docker bem-sucedidos. `npm ls tar --all` retornou árvore vazia (exit 1 esperado para pacote ausente). O lockfile foi atualizado por resolução normal de peers/dependências coordenadas; não foi utilizado npm audit fix --force. Angular CLI 22 remove pacote do grafo em vez de tentar forçar tar 8 em consumidores de versão 7. Isso elimina a causa das 11 ocorrências no projeto, dentro do alcance da auditoria npm nesta data.

Migrações: revisadas as coleções oficiais da linha 21 (aplicação já usa control flow block, application builder, moduleResolution bundler, ES2022, sem SSR/Karma, APIs de navegação ou bootstrap obsoletas relevantes). A linha 22 foi executada em cópia temporária com `ng update --migrate-only`; a primeira tentativa falhou por cache npm padrão sem permissão, repetida com cache provisionado e aprovada. Aplicadas somente as alterações de fonte geradas que preservam semântica anterior: ChangeDetectionStrategy.Eager, withXhr e adaptação de navegação opcional. Não aplicada a sugestão de suprimir diagnósticos de template; strictTemplates e tsconfig originais foram mantidos, build aprovado. Sem novas funcionalidades nem alteração de design/rotas/contratos. Os arquivos migration-*-review.diff representam a revisão das sugestões; a sugestão de tsconfig não integra a solução.

## Imagem final e risco residual global

A imagem original Node 22 inclui npm global 10.9.9 e tar 7.5.22. O npm latest 12.2.3 ainda declara tar ^7.5.22 (metadata npm-global-candidato.json), portanto a troca do npm não comprova correção. O Dockerfile mantém builder Node 22 Alpine 3.24 e utiliza estágio **final independente** Alpine 3.24, copiando apenas executável Node e bibliotecas C++/GCC/CA necessárias, bundle Angular e servidor Node. Sem copiar camadas do builder nem npm/npx/node_modules; mesmo usuário não root e portas/arquitetura.
Inspeção do contêiner final: Node 22.23.5, Alpine 3.24.4, uid 1000, npm/npx ausentes; busca no filesystem raiz por tar/package.json vazia, exit 0. Inspeção inicial com usuário não root terminou 1 por permissões de leitura de caminhos do sistema, repetida separando identidade de execução e inspeção de filesystem com uid 0, restrita ao filesystem raiz. Nenhum resultado falso de ausência foi registrado.

**Ressalva:** o npm global do estágio de build continua contendo tar 7.5.22, verificado em imagem de inspeção do builder. O npm audit do projeto não audita a ferramenta npm global nem pacotes do sistema operacional. A correção da causa no projeto e a remoção do pacote vulnerável da imagem de runtime estão comprovadas; a atualização do próprio npm do builder ainda depende de versão compatível do fornecedor. Recomenda-se separar e revisar esse risco de supply chain e restringir o builder a entradas confiáveis. Não declarar todos os componentes do ambiente livres de vulnerabilidades nem afirmar que o código do tar global foi atualizado. Nenhuma versão global incompatível foi forçada.

## Homologação e comparação
Docker Compose candidato em projeto separado, 4203, API real .NET 10.0.15 em backend:3300 e PostgreSQL pgr-postgres:5432, oito índices aprovados. Versão funcional na porta 4202 permanece ativa; health 200 em ambas. Quatro contêineres (dois frontends, backend, banco), os três da topologia candidata simultaneamente operacionais. Build final bem-sucedido.
**11/11 testes passaram em 9,4 s** na candidata; mesma suíte anterior 11/11. Cinco screenshots PNG (1440×1000) idênticos byte a byte aos da versão funcional restaurada, SHA-256 registrados em comparacao-telas.txt. Cenários de filtros, semáforos, gráficos, abas, detalhes, navegação móvel, vazio, erros e retry aprovados. Sem regressão identificada nos cenários exercitados. Sem benchmarks definitivos; duração de suíte e métricas incidentais não implicam ganho de performance.
Imagem base funcional 168.550.046 bytes; candidata 144.613.637 bytes conforme docker image inspect (tamanho informado pelo daemon, não medição de desempenho). Bundle inicial de produção candidato 283,91 kB, tamanho estimado pelo CLI, lazy chunks mantidos.

## Reprodução
Usar branch investigativa (não modificar PR #12):
```sh
cd frontend
npm ci
npm audit --json
npm audit --omit=dev --json
npm run build
cd ..
docker build --secret id=proxy_ca,src="$CODEX_PROXY_CERT" -t cr-digital-angular-seguro-frontend frontend
CR_FRONTEND_PORT=4203 API_TARGET=http://backend:3300 docker compose -p cr-digital-angular-seguro -f frontend/compose.yml up -d --no-build
curl -fsS http://localhost:4203/health
cd frontend
FRONTEND_URL=http://localhost:4203 CHROMIUM_PATH=/usr/bin/chromium EVIDENCE_DIR=/tmp/angular-seguro npm test
```
API e PostgreSQL devem estar ativos na rede cr-digital_default conforme PRs #11/#13. Para auditoria linha 21, usar cópia temporária do manifest/lock original, ajustar framework/compiler-cli para 21.2.27 e CLI/build para 21.2.31, executar npm install --package-lock-only --ignore-scripts e npm audit --json. Para revisar mudanças 22, instalar dependências coordenadas e executar ng update @angular/core --migrate-only --from=20.3.36 --to=22.3.2 --allow-dirty e ng update @angular/cli --migrate-only --from=20.3.43 --to=22.3.0 --allow-dirty em cópia descartável. Não aplicar supressões de diagnósticos. A CA é montada apenas durante npm ci, não incorporada à imagem.

## Aceite
- [x] Zero ocorrências no npm audit completo **do projeto**.
- [x] Zero ocorrências no npm audit de produção.
- [x] Ausência do tar global vulnerável na imagem final (remoção do npm, ressalva builder).
- [x] Compilação, três serviços simultâneos, 11 testes e cinco telas.
- [x] Nenhuma regressão identificada nos cenários testados.
- [x] Evidências no GitHub, branch investigativa isolada.
- [ ] Aprovação final e incorporação ao PR #12: aguardando Tech Lead e Clarinha.
