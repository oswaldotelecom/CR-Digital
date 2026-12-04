# Avaliação direcionada do tar — PR #12 / issue #4

Dudu | Clarinha e Tech Lead | 04/12/2026. Referência funcional antes da tentativa: `a59c0f4`, branch `feat/issue-4-frontend-integracao`.

**Parecer: candidato rejeitado por incompatibilidade comprovada.** Não foi mantida alteração de dependências ou Dockerfile. A solução funcional foi restaurada e homologada. Gate de segurança permanece pendente.

## Origem e seleção

- tar 7.5.24 é uma dependência exclusivamente de desenvolvimento do Angular CLI 20.3.43, deduplicada entre pacote 21.5.1 (declara ^7.4.3) e node-gyp 12.4.0 (declara ^7.5.4, por meio de @npmcli/run-script).
- A auditoria anterior agrupa 19 avisos do tar (18 altos e 1 moderado) em uma ocorrência de pacote classificada como alta. O intervalo agregado vulnerável é <=8.0.1. A versão candidata 8.1.2, disponível no registry, satisfaz a condição de segurança conhecida e exige Node >=22, compatível com host Node 24 e imagem Node 22.
- O candidato está fora dos intervalos semver declarados pelos consumidores. Por isso, a instalação via override foi estritamente experimental, condicionada à validação explícita das interfaces de consumo.

## Resultados

| Estado | tar projeto | Moderadas | Altas | Críticas | Produção |
|---|---|---:|---:|---:|---:|
| Inicial | 7.5.24 | 10 | 1 | 0 | 0 (homologação anterior) |
| Candidato — rejeitado | 8.1.2 | 10 | 0 | 0 | 0 |
| Final restaurado | 7.5.24 | 10 | 1 | 0 | 0 |

O override exato eliminou o alerta alto no NPM e não atualizou Angular nem dependências não relacionadas; npm ci e build Angular passaram. Entretanto, um teste de compatibilidade com arquivo comum criado localmente falhou ao usar `pacote.extract`. O consumidor cria um extractor stream com `tar.x(options)`; tar 8.1.2 requer input ou file e lança `TypeError: extract needs input or file`. O teste equivalente com tar 7.5.24 restaurado passou, incluindo extração por arquivo e stream. Isso demonstra que build Angular isolado não cobre a compatibilidade dos consumidores de tar. O primeiro fixture experimental falhou por ausência do Arborist exigido pelo modo de empacotamento de diretório de pacote; foi substituído por tar.c + pacote.extract, sem alterar dependências. O script de teste final usa somente arquivos benignos locais, não é exploração de vulnerabilidade.

Em cumprimento ao gate, o override, lockfile e tentativa não executada de ajuste do Dockerfile foram revertidos; não houve migração Angular, force, patch de consumidor ou publicação de versão incompatível. Não se executou Docker ou suíte e2e com o candidato rejeitado. `npm ci`, auditorias e build foram repetidos com a versão restaurada. Angular core 20.3.36, CLI/build 20.3.43 e compiler-cli 20.3.36 preservados.

## Imagem final: ressalva

A versão restaurada não contém o tar do projeto em /app/node_modules, mas a inspeção do filesystem do contêiner encontrou tar 7.5.22 dentro do npm global que acompanha node:22-alpine, independente do lock do projeto. Portanto **não se pode confirmar ausência de tar vulnerável da imagem final**. A imagem final não executa npm para servir a aplicação. Remover a ferramenta npm da etapa de runtime ou selecionar uma base runtime adequada é mitigação separada, não corrige a cadeia de build; não foi aplicada após interrupção do candidato, aguardando decisão.

## Homologação da versão funcional restaurada

Build Docker executado (camadas em cache), frontend recriado na porta 4202, com os três contêineres simultâneos na rede Docker. API real .NET 10.0.15, PostgreSQL com oito índices, health 200 via frontend. **11/11 testes aprovados em 10,1 s:** cinco telas, filtros, gráficos, indicadores, navegação, abas, vazio, erro e retry. Nenhuma regressão identificada na suíte. Capturas novas em telas-restauradas/. Telemetria incidental da suíte não é benchmark definitivo. Design, backend, banco e evidências anteriores preservados.

## Reprodução e evidências

Na pasta frontend (somente em branch de avaliação):
```sh
npm ls tar
npm explain tar
npm audit --json
npm view tar@8.1.2 version engines exports dist.integrity --json
npm pkg set overrides.tar=8.1.2
npm install --package-lock-only --ignore-scripts
npm ci
npm audit --json
npm audit --omit=dev --json
npm run build
NODE_PATH="$PWD/node_modules" node ../docs/benchmark/to-be/frontend/tar-pr12/compatibilidade.cjs
# Candidato rejeitado: restaurar package.json/package-lock.json/Dockerfile a partir da referência funcional,
# executar npm ci, repetir auditorias e teste de compatibilidade; depois, na raiz:
docker build --secret id=proxy_ca,src="$CODEX_PROXY_CERT" -t frontend-frontend frontend
CR_FRONTEND_PORT=4202 API_TARGET=http://backend:3300 docker compose -f frontend/compose.yml up -d --no-build --force-recreate
cd frontend
FRONTEND_URL=http://localhost:4202 CHROMIUM_PATH=/usr/bin/chromium EVIDENCE_DIR=/tmp/tar-pr12-restaurado npm test
```
- tar-antes/depois/restaurado.txt e tar-explain-*.txt: versões e cadeia.
- audit-*.json e audit-exits.txt: auditorias reais, incluindo candidato e restauração.
- candidato.patch: diff experimental, **não aplicado** na entrega.
- compatibilidade*.log e compatibilidade.cjs: falha real e controle restaurado (linha de código minificado excessiva omitida do stack).
- npm-ci*.log, build*.log, docker*.log: instalação e builds.
- runtime-*.txt, servicos-restaurados.log, testes-restaurados.log e telas-restauradas/: evidências do runtime e homologação.

## Moderadas remanescentes

Na auditoria do candidato: @angular/cli, @sigstore/tuf, @tufjs/models, glob, ignore-walk, minimatch, npm-packlist, pacote, sigstore, tuf-js. As mesmas dez permanecem na versão restaurada, além de tar alto. Nenhuma dependência de produção apresentou ocorrência. Não houve tentativa de correção moderada fora do escopo.

## Aceite e decisão
- [ ] Zero altas/críticas na versão funcional: não atingido (1 alta).
- [x] Zero ocorrências de produção pelo npm.
- [x] Angular preservado.
- [x] Três contêineres simultâneos, onze testes e cinco telas funcionais.
- [x] Nenhuma regressão na suíte da versão restaurada.
- [ ] Ausência de tar vulnerável na imagem: não atingido (npm global).
- [x] Evidências e PR #12 atualizados.

Impedimento comunicado à [issue #4](https://github.com/oswaldotelecom/CR-Digital/issues/4#issuecomment-7405567956). Recomenda-se aguardar versão compatível dos consumidores ou autorização para alterar a cadeia de build; avaliar, separadamente, runtime sem npm. Não mesclar PR sem aprovação.
