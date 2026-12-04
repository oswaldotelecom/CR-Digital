# Homologação complementar — checkout limpo LF

**Responsável:** Cleitinho. **Destinatários:** Clarinha e Tech Lead.  
**PR:** #14. **Branch:** cleitinho/fix-csv-lf. **Revisão efetivamente carregada:** 296bbc6697605e49364a2ef6abf4f0ec7339984b.  
**Data:** 04/12/2026, timestamps UTC nos logs.

## Manual

O manual de instalação está em `README.md` na raiz do repositório, seção 2 → **Solução de problemas no Windows — CSVs CRLF**. A seção documenta LF (0A), CRLF (0D 0A), falha da combinação de terminadores, regra definitiva em .gitattributes, normalização em memória no inicializador, procedimento para checkout existente, comandos de verificação e preservação do volume. Relatório anterior e reprodução da falha em [../README.md](../README.md).

## Execução efetiva

1. Clone limpo da revisão publicada, usando `git clone --local --no-hardlinks --config core.autocrlf=true --branch cleitinho/fix-csv-lf` para diretório temporário. `git status --porcelain` vazio antes e depois da carga.
2. `git ls-files --eol -- sql/dados/*.csv`, `git check-attr text eol -- sql/dados/*.csv`, análise dos bytes e `sha256sum -c docs/benchmark/as-is/backend/dataset-sha256.txt`. Os 14 CSVs retornaram i/lf, w/lf, text eol=lf; zero bytes CR e 14/14 SHA-256 iguais à massa original.
3. Volume novo exclusivo `cr-digital-homologacao-lf_pgr_postgres_data`, container `pgr-postgres-homologacao-lf`, porta loopback 55442, criado por Compose override com projeto `cr-digital-homologacao-lf`. Antes de iniciar, o volume não existia. `SELECT count(*) FROM pg_tables WHERE schemaname='public'` retornou zero após servidor pronto, antes de carregar.
4. A partir do clone limpo, executei `node scripts/inicializar-postgres.js` com COMPOSE_PROJECT_NAME e PGR_COMPOSE_OVERRIDE apontando para o ambiente isolado. É o mesmo entrypoint dos wrappers Bash e PowerShell, sem passar texto CSV pelo shell. Foram carregados os CSVs versionados, sem chamar gerador, e aplicada a migration aprovada.
5. Consultei integridade.sql e indices.sql da issue #3. Comparei snapshot byte a byte com `antes-dados.txt` (contagens, checksums de dados, colunas e constraints); comparei definições/flags dos índices com `reaplicado-indices.txt`. Validei health e versão. Conferi novamente o checkout e hashes. Parei somente o container de teste; o volume novo foi mantido. Comparação de `docker volume ls` antes/depois confirmou nenhum volume removido.

## Resultado

| Validação | Resultado |
|---|---|
| Checkout limpo com core.autocrlf=true | 14/14 CSVs LF |
| SHA-256 original, antes e depois da carga | 14/14 idênticos |
| Tabelas antes da carga | 0 |
| PostgreSQL | 16.16 |
| Tabelas carregadas | 14 |
| Registros carregados | 424.425 |
| Índices | 23 válidos (15 originais + 8 aprovados) |
| Dados, colunas e constraints | Snapshot idêntico à issue #3 |
| Definições dos oito índices adicionais | Idênticas ao TO-BE aprovado |
| Health check | healthy |
| Volumes existentes removidos | 0 |
| Checkout após carga | Limpo, sem alterações |

**Evidências:** checkout.log, bytes-csv.log, carga-limpa.log, tabelas-antes.txt, dados-carregados.txt, indices-carregados.txt, health.log, volumes-antes.txt, volumes-depois.txt, volumes-removidos.txt, checkout-pos-carga.log e validacao-final.log, entre outros.

**Limitação:** ambiente Linux Cloud; core.autocrlf=true reproduz a política de checkout Windows, não constitui teste nativo Windows. PowerShell não disponível. Nenhum benchmark realizado. A carga limpa no Docker foi executada com sucesso neste Linux. A homologação local Windows anteriormente relatada pelo Tech Lead não é reivindicada como teste executado por Cleitinho.

Sem regeneração, alterações de CSV/schema/migration, exclusão de volume ou merge. Aguardar revisão.
