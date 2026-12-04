# Correção CRLF dos CSVs — homologação Windows

Responsável: Cleitinho. Destinatários: Clarinha e Tech Lead. Base develop `34e1f72`; branch `cleitinho/fix-csv-lf`. Teste realizado em Linux Cloud, Docker PostgreSQL 16.16, Node 24.22.3 e Compose 2.40.3.

## Causa e correção

O incidente relatado na homologação Windows foi reproduzido: os CSVs terminavam em CRLF, enquanto o fluxo do inicializador Node combinava comandos SQL e delimitador COPY em LF. O código removia o CRLF final e juntava o conteúdo ao delimitador usando LF, produzindo terminadores inconsistentes dentro do COPY. PostgreSQL retornou:

```
ERROR:  unquoted newline found in data
HINT:  Use quoted CSV field to represent newline.
CONTEXT:  COPY planta, line 13
```

A transação falhou (exit 1), e a consulta ao catálogo confirmou **zero tabelas** após rollback.

- Não havia .gitattributes em develop. Foi criada somente a regra `/sql/dados/*.csv text eol=lf`; as demais configurações Git permanecem inalteradas.
- O inicializador comum normaliza exclusivamente CRLF para LF **em memória** antes de concatenar os blocos COPY; não reescreve nem regenera CSVs. A massa original versionada já era LF, sem bytes CR.
- Manual README.md atualizado: carga sem gerador, procedimento PowerShell para checkout antigo, verificações e alerta contra operações destrutivas.
- Wrappers Bash e PowerShell já delegam para o mesmo Node e não exigiram alteração. Bash validado com `bash -n` e execução efetiva; JS com `node --check`. PowerShell revisado estaticamente; não disponível neste Cloud, portanto não foi executado em Windows. Checkout com core.autocrlf=true foi simulado efetivamente em Linux.

## Evidências

| Teste | Resultado |
|---|---|
| Checkout novo com core.autocrlf=true | Todos os 14 CSVs i/lf, w/lf, text eol=lf |
| SHA-256 do checkout e da massa original | 14/14 iguais à baseline |
| Script anterior com cópia CRLF | Falha reproduzida, exit 1, nenhuma tabela persistida |
| Script corrigido com a mesma cópia CRLF | 14 tabelas, 424.425 registros, 23 índices válidos |
| Reaplicação isolada | Checksum idêntico, sem COPY |
| Reaplicação no banco original | Checksum idêntico e 23 índices válidos |
| Definições de 8 índices aprovados + 15 originais | Idênticas ao TO-BE aprovado |

Os snapshots incluem contagens, MD5 agregado ordenado por tabela, colunas e constraints, comparados byte a byte com a issue #3. Os hashes dos CSVs originais foram comparados à referência de Serjão. Os arquivos de dados, schema SQL, migrations, Compose e wrappers permanecem inalterados. Não houve benchmark nem modificação de dados no original; contêiner original permanece healthy.

## Como reproduzi

1. No checkout da revisão antiga, exportei uma cópia descartável de `docker-compose.yml`, `scripts/` e `sql/` usando `git archive HEAD docker-compose.yml scripts sql | tar -x -C "$TEST"`, sem o gerador.
2. Na cópia descartável, converti os bytes LF em CRLF (`b.replace(b'\n',b'\r\n')`), conferindo inversão e SHA-256 contra originais; log copia-crlf.log.
3. Criei override Compose com nome pgr-postgres-crlf-teste, porta loopback 55441 e projeto independente cr-digital-crlf-teste. Executei `bash "$TEST/scripts/carga.sh"` com `COMPOSE_PROJECT_NAME` e `PGR_COMPOSE_OVERRIDE` configurados. Registrei falha e zero tabelas.
4. Substituí apenas a cópia do inicializador pela correção, mantendo os arquivos CRLF. Rodei novamente o mesmo comando no volume isolado e reapliquei. Comparei snapshots com `docs/benchmark/to-be/database/integridade/antes-dados.txt` e inventário com `reaplicado-indices.txt`. Parei somente o contêiner de teste, preservando volume para auditoria.
5. Clone separado via `git clone --local --no-hardlinks --no-checkout`; checkout `git -c core.autocrlf=true checkout`, conferência `git ls-files --eol -- sql/dados` e `sha256sum -c docs/benchmark/as-is/backend/dataset-sha256.txt`.
6. No ambiente original, executei `bash scripts/carga.sh`, snapshots de integridade/índices e SHA-256, sem regeneração. Verificação final de escopo via `git diff --exit-code 34e1f72 -- sql docker-compose.yml scripts/carga.sh scripts/carga.ps1 backend frontend legado`.

Logs reais nesta pasta. Consulte validacao-final.log para resultado final; antes-correcao.log corresponde à falha reproduzida intencionalmente, não a uma falha pendente.

Aguardar revisão técnica; sem merge.

## Homologação complementar

A carga limpa a partir de checkout LF com core.autocrlf=true e volume exclusivo foi executada e comprovada em [homologacao/README.md](homologacao/README.md).
