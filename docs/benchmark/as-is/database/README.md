# Issue #3 — PostgreSQL AS-IS (Cleitinho)

**Destinatários:** Tech Lead e Clarinha. **Estado:** AS-IS coletado, aguardando aprovação para TO-BE.
**Data:** 04/12/2026, 02:59–03:01 (Brasília, UTC−03; logs em UTC).

## Referência e condições

- Base develop: `6a617ef11ca85ce3202e519338b6000863130699`.
- Tag baseline-legado: `42540047c640d51b40fd97557a9b8c01249ab1ec`.
- Branch: `cleitinho/issue-3-as-is`. Diff entre referência e tag em SQL, legado e Compose vazio.
- PostgreSQL 16.16, imagem postgres:16-alpine, ID e hashes em resultados/ambiente.log.
- Linux x86_64, 5 CPUs visíveis, memória host 18.007 MiB, sem swap; Docker 29.9.2 / Compose 2.40.3; container sem limites explícitos de CPU/memória, stats mostra 16 GiB. O banco respondeu ao pg_isready e está healthy.
- Container preexistente retomado (não recriado); recuperação automática registrada no log de startup. Não houve recarga, DDL, DML, migration, criação de índices ou ajuste de configuração.
- Parâmetros originais: shared_buffers 128 MiB, work_mem 4 MiB, effective_cache_size 4 GiB, random_page_cost 4, seq_page_cost 1, autovacuum ativo, track_io_timing desligado. O inventário completo contém configurações, restrições, índices e estatísticas.
- Sessões ativas externas: 0 nos dois instantes amostrados. Execução serial, um cliente por consulta; sem teste de concorrência nem intervenção no cache. A contagem anterior aqueceu parte do cache. A primeira execução é cache não controlado (não chamar de cold cache); repetições 2–6 tipicamente quentes. Não houve flush de cache. Todos os últimos planos registraram zero shared reads, não implicando ausência de I/O físico no primeiro teste.
- Estatísticas de pg_stat_user_tables estavam zeradas e datas de analyze vazias antes/depois, possivelmente associadas à recuperação; não foi executado ANALYZE manual para preservar estado. Estimativas de cardinalidade devem ser reavaliadas em comparação futura. Não inferir inexistência de linhas a partir dessas estatísticas.

## Inventário efetivo

14 tabelas, 424.425 registros (COUNT(*) efetivo), 14 PKs, 20 FKs, uma UNIQUE adicional e 15 índices B-tree únicos, sem índices secundários. A contagem de cada tabela coincide com o CSV original (parser CSV); a igualdade de contagem não constitui prova de igualdade byte a byte do conteúdo. Hashes dos arquivos de origem registrados.

Índices: comentario_pkey, dashboard_snapshot_pkey, escalonamento_pkey, indicador_pkey, indicador_valor_pkey, meta_indicador_pkey, pessoa_pkey, piap_pkey, pilar_pkey, plano_acao_pkey, planta_pkey, planta_codigo_key, reuniao_pkey, reuniao_pilar_pkey (reuniao_id,pilar_id), reuniao_usuario_pkey (reuniao_id,pessoa_id). Salvo planta_codigo_key (codigo) e as duas chaves compostas, todos indexam id. Definições reais: resultados/inventario.log.

## Metodologia e resultados

14 SELECTs representativos, extraídos dos contratos e da implementação legada e parametrizados com valores fixos em consultas.sql. Seis execuções por SQL, em transação READ ONLY com rollback, utilizando EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON), total de 84 planos. Tempos abaixo são Execution Time do servidor (não incluem planejamento, rede, desserialização, agregação do aplicativo nem duração HTTP). Mediana das repetições 2–6; blocos e descartes da sexta execução. Planejamento, mínimos, máximos e valores individuais nos dados brutos.

| ID | Consulta | Primeira ms | Mediana ms | Retorno | Hits/reads | Plano | Linhas descartadas |
|---|---|---:|---:|---:|---:|---|---:|
| Q01 | Reuniões planta 1/N1 | 0,103 | 0,076 | 12 | 6/0 | Index Scan + Limit | 135 |
| Q02 | Presença por reunião | 0,299 | 0,117 | 4 | 6/0 | Index Scan | 0 |
| Q03 | Pilares por reunião | 0,164 | 0,099 | 6 | 7/0 | Index Scan | 0 |
| Q04 | Valores por reunião | 73,502 | 4,138 | 4 | 1448/0 | Seq Scan | 63.996 |
| Q05 | Planos por reunião | 3,891 | 1,358 | 1 | 408/0 | Seq Scan | 17.999 |
| Q06 | PIAPs por reunião | 13,349 | 0,806 | 1 | 275/0 | Seq Scan | 7.999 |
| Q07 | Últimos snapshots | 2,690 | 1,054 | 10 | 315/0 | Seq Scan + Sort + Limit | 11.006 |
| Q08 | Medições planta/período | 2,871 | 2,219 | 8 | 630/0 | Seq Scan + Limit | 29.002 |
| Q09 | Meta planta/indicador/período | 0,995 | 0,520 | 1 | 70/0 | Seq Scan + Limit | 9.388 |
| Q10 | Escalonamentos por PIAP | 2,120 | 0,829 | 1 | 250/0 | Seq Scan + Sort | 13.222 |
| Q11 | Comentários recentes do PIAP | 4,163 | 2,273 | 2 | 547/0 | Seq Scan + Sort + Limit | 24.998 |
| Q12 | Listagem PIAPs | 0,085 | 0,086 | 12 | 3/0 | Index Scan + Limit | 0 |
| Q13 | Listagem escalonamentos | 0,117 | 0,078 | 15 | 3/0 | Index Scan + Limit | 0 |
| Q14 | Reunião por PK | 0,226 | 0,190 | 1 | 6/0 | Index Scan | 0 |

## Gargalos comprovados e riscos

- Q04: 63.996 descartes para apenas 4 linhas. Primeira leitura de 1.448 blocos (~11,3 MiB na granularidade de 8 KiB, sem inferir disco físico), 73,502 ms; mediana 4,138 ms. Execução adicional para print: 5,241 ms. Prioridade alta.
- Q08 e Q11: medianas 2,219 e 2,273 ms; 29.002 e 24.998 descartes, respectivamente. Q08 possui LIMIT e não percorre obrigatoriamente todos os registros.
- Q05, Q06, Q07, Q09 e Q10 também produzem Seq Scan; Q07/Q10/Q11 ordenam resultados. Candidatos a análise de índices alinhados aos filtros, sem implementá-los.
- Q02/Q03/Q14 demonstram acesso via índices existentes. Q01 utiliza PK para ordenação e filtra linhas; não equivale a índice por planta/nível.
- O código legado repete consultas por reunião, medições, metas, PIAPs e comentários (padrão N+1). Trata-se de constatação estática; não foi medido tempo HTTP nem contado número efetivo de chamadas por requisição neste benchmark de banco. Coordenar com Serjão para validar impacto agregado.
- LIMIT sem ORDER BY (Q08/Q09) não determina a ordem da seleção; eventual mudança de plano poderá alterar o subconjunto. Validar contratos e resultados antes do TO-BE.
- Sem teste de carga/concomitância, sem I/O timing e sem cache frio controlado; não extrapolar latência nem throughput para produção. Repetir com mesma massa, parâmetros, recursos, consultas e condições, registrando diferenças de estatísticas/cache e eventuais regressões.

## Reproduzir e comparar

Pré-requisitos: Docker/Compose, Python 3, Git e PostgreSQL 16 com a massa original já carregada (não rodar gerador ou scripts destrutivos se existente).

```bash
docker compose start pgr-postgres
docker compose exec -T pgr-postgres pg_isready -U pgr_dev -d pgr_teste
# Novo diretório, para não sobrescrever os registros desta rodada:
bash docs/benchmark/as-is/database/benchmark.sh /tmp/cr-digital-benchmark-as-is
```

O script não inicializa nem altera dados; usa o container existente. O arquivo consultas.sql fixa os parâmetros; manter no comparativo TO-BE, e conservar o primeiro resultado separado das repetições. A comparação de massa e o resumo são gerados por resumir.py. O screenshot retrata a saída textual real da consulta Q04 e a massa, não uma execução independente de toda a bateria.

## Artefatos

- benchmark.sh, consultas.sql, inventario.sql, resumir.py: coleta e sumarização.
- resultados/ambiente.log, inventario.log, massa.csv, estatisticas-final.log, carga-final.log: referência, parâmetros, catálogos, volume e condições.
- resultados/Q01-1.json até Q14-6.json: 84 planos reais originais e stderr correspondente.
- resultados/medicoes.csv e resumo.tsv: dados tabulares e agregados.
- postgres-startup.log e execucao.log: logs de retomada/coleta.
- resultados/Q04-print.log e print-plano-massa.jpg: execução adicional e captura real do terminal.

**Parecer para aprovação:** AS-IS concluído. Nenhuma otimização aplicada. Não iniciar migrations, índices nem TO-BE até aprovação do Tech Lead.
