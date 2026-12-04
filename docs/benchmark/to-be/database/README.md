# Issue #3 — PostgreSQL TO-BE (Cleitinho)

**Destinatários:** Clarinha e Tech Lead. **Escopo:** otimização exclusiva de índices da API legada, sem remodelagem nem mudança de código.  
**Base develop:** `fe42e9a19eac385fc1cd9ebb97ef388da9cacb22` (contém AS-IS dos três agentes); **baseline-legado:** `42540047c640d51b40fd97557a9b8c01249ab1ec`. Branch `cleitinho/issue-3-indexes`. Data 04/12/2026, UTC nos logs (Brasília UTC−03).

## Implementação e justificativas

Migration versionada `sql/migrations/003_20261204_indice_performance.up.sql` e rollback `.down.sql`. Ambos transacionais; nomes explícitos, sem IF NOT EXISTS para não mascarar divergência em implantação. Em produção, CREATE INDEX normal bloqueia escritas concorrentes durante construção; planejar janela de manutenção. Avaliar CONCURRENTLY em outro escopo se necessário. Não há alteração de tabelas, colunas, tipos, restrições, chaves, massa, configuração ou legado. Nenhuma migration aplicada no banco original.

| Índice | Colunas | Plano AS-IS |
|---|---|---|
| idx_indicador_valor_reuniao | reuniao_id | Q04: 63.996 linhas descartadas |
| idx_plano_acao_reuniao | reuniao_id | Q05: 17.999 descartes |
| idx_piap_reuniao | reuniao_id | Q06: 7.999 descartes |
| idx_dashboard_snapshot_planta_periodo_id | planta_id, periodo DESC, id DESC | Q07: filtro, sort, limit |
| idx_indicador_valor_planta_periodo | planta_id, periodo | Q08: filtro composto |
| idx_meta_indicador_planta_indicador_periodo | planta_id, indicador_id, periodo | Q09: filtro composto |
| idx_escalonamento_piap_id | piap_id, id | Q10: filtro e ordenação |
| idx_comentario_entidade | entidade_tipo, entidade_id | Q11: filtro polimórfico e sort pequeno |

Não foram criados índices para Q01–Q03 e Q12–Q14, pois os planos já utilizavam PKs e o volume lido era pequeno. Os oito índices finais são usados pelo otimizador nas respectivas consultas. Os simples são distintos dos compostos por seus prefixos; não se adicionaram índices redundantes em planta_id de medições/metas/snapshots ou piap_id de escalonamentos.

### Alternativa descartada

O candidato inicial para comentários incluía criado_em DESC. Embora eliminasse sort em Q11, alterou a ordenação do array de comentários do resumo (SQL legado sem ORDER BY). A comparação estrita reprovou 30/180 respostas; IDs 5518,24443 passaram a 24443,5518, com conteúdo idêntico. Após rollback, o índice final mantém apenas o filtro, deixando sort explícito para Q11 e preservando ordem observada do resumo. Evidências da alternativa rejeitada em `candidato-ordenacao/`, não contabilizadas como resultado final. O contrato não garante ordem onde o SQL omite ORDER BY; preservá-la nesta massa não garante todas as distribuições possíveis.

## Ambiente, controle e integridade

- PostgreSQL 16.16, Docker 29.9.2 / Compose 2.40.3, 5 CPUs visíveis (quota 4), memória cgroup 16 GiB, Linux x86_64 Xeon 8573C; API Release .NET 8.0.34 compilada com SDK 10.0.404. Build sem avisos/erros.
- Criado banco **pgr_issue3_bench** por TEMPLATE pgr_teste no mesmo contêiner PostgreSQL. Clone separado das tabelas originais; memória e CPU do contêiner permanecem compartilhadas, original ocioso durante as medições. Sem alteração de configuração nem flush de cache. AS-IS de Serjão tinha limite de 32 GiB, por isso foi repetida linha de controle sem índices no mesmo ambiente atual. Comparações históricas e pareadas são apresentadas separadamente; não atribuir diferença histórica exclusivamente aos índices.
- `integridade/`: checksums por tabela (MD5 agregado de hashes por linha JSONB, ordenado independentemente do plano), contagens, definição das 35 constraints e metadados de todas as colunas. Original = clone inicial; aplicação = antes; rollback = antes e restaurou 15 índices; reaplicação = aplicado e 23 índices válidos. Todos os 424.425 registros permanecem idênticos nos checksums. MD5 serve aqui para detectar divergências acidentais, não prova criptográfica.
- `integridade/validacao.log`: resultados dos comandos e comparações; `antes-*`, `aplicado-*`, `revertido-*`, `reaplicado-*` e snapshots pós-HTTP.
- `ambiente.log`, `build.log`, logs de cada rodada SQL/HTTP: parâmetros, versões, recursos, datas e condições. A rodada SQL controle/otimizado reutiliza integralmente o script AS-IS, seleção de parâmetros e seis execuções por consulta, READ ONLY + ROLLBACK. Cache não controlado: primeira execução separada das demais; mediana 2–6. SQL mede execução no servidor, não HTTP.

## Resultados SQL

As 14 consultas foram repetidas seis vezes na rodada final (84 planos). O mesmo número de planos foi capturado no controle local e no candidato descartado. O arquivo comparacao-sql.csv contém comparação histórica e local, blocos, descartes, nome do índice, tipo de plano e cardinalidade. Ganho = (antes − depois) / antes × 100; negativo indica regressão. Dados brutos em sql-controle/ e sql-otimizado/.

| ID | AS-IS histórico ms | Controle ms | TO-BE ms | Ganho vs controle | Blocos controle → TO-BE | Plano TO-BE |
|---|---:|---:|---:|---:|---|---|
| Q01 | 0.076 | 0.131 | 0.129 | 1.53% | 6 → 6 | Limit / Index Scan |
| Q02 | 0.117 | 0.130 | 0.111 | 14.62% | 6 → 6 | Index Scan |
| Q03 | 0.099 | 0.106 | 0.109 | -2.83% | 7 → 7 | Index Scan |
| Q04 | 4.138 | 4.642 | 0.187 | 95.97% | 1448 → 9 | Bitmap Heap Scan / Bitmap Index Scan |
| Q05 | 1.358 | 1.089 | 0.155 | 85.77% | 408 → 6 | Index Scan |
| Q06 | 0.806 | 0.829 | 0.138 | 83.35% | 275 → 6 | Index Scan |
| Q07 | 1.054 | 1.146 | 0.125 | 89.09% | 315 → 12 | Limit / Index Scan |
| Q08 | 2.219 | 1.964 | 0.177 | 90.99% | 630 → 10 | Limit / Bitmap Heap Scan / Bitmap Index Scan |
| Q09 | 0.520 | 0.482 | 0.063 | 86.93% | 70 → 3 | Limit / Index Scan |
| Q10 | 0.829 | 0.930 | 0.124 | 86.67% | 250 → 6 | Index Scan |
| Q11 | 2.273 | 2.339 | 0.108 | 95.38% | 547 → 10 | Limit / Sort / Index Scan |
| Q12 | 0.086 | 0.089 | 0.089 | 0.00% | 3 → 3 | Limit / Index Scan |
| Q13 | 0.078 | 0.077 | 0.081 | -5.19% | 3 → 3 | Limit / Index Scan |
| Q14 | 0.190 | 0.169 | 0.145 | 14.20% | 6 → 6 | Index Scan |

**Espaço:** 11,640,832 → 16,162,816 bytes de índices; +4,521,984 bytes (4.312 MiB, 38.85%). Todos os oito novos índices validos e usados. Q04–Q11 passam de Seq Scan para Index Scan/Bitmap Index Scan; em Q11 permanece sort de dois registros para respeitar o contrato. Q03/Q13 apresentam pequena regressão de tempo com plano inalterado; não atribuir causalidade aos novos índices.

## Benchmark HTTP

Metodologia integral de Serjão (`docs/benchmark/as-is/backend/benchmark.py`, inalterado), seis endpoints, 3 warmups + 30 medições por rota, cliente sequencial, processo Release novo, mesmos parâmetros, mesma porta 3300 e mesmo binário em ambas as rodadas. Somente o banco clonado recebeu índices. 198 chamadas por rodada, 180 medidas, sem falhas HTTP/estrutura. O contador legado reportou 7.530 consultas SQL nas 180 requisições em cada rodada: índices não reduzem round-trips. p50/p95 nearest-rank em milissegundos, medidos no cliente.

| Rota | p50 histórico | p50 controle | p50 TO-BE | Ganho p50 (%) | p95 histórico | p95 controle | p95 TO-BE | Ganho p95 (%) | SQL/req |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| health | 8.234 | 8.544 | 7.912 | 7.4 | 11.865 | 12.172 | 10.575 | 13.12 | 1.0 |
| reunioes | 491.599 | 513.28 | 489.147 | 4.7 | 566.868 | 564.449 | 545.05 | 3.44 | 61.0 |
| dashboard | 808.953 | 811.735 | 822.993 | -1.39 | 939.505 | 897.754 | 1127.369 | -25.58 | 96.0 |
| piaps | 413.873 | 414.177 | 381.453 | 7.9 | 908.233 | 444.812 | 421.065 | 5.34 | 45.0 |
| escalonamentos | 159.926 | 156.896 | 163.243 | -4.05 | 221.795 | 174.964 | 190.271 | -8.75 | 20.0 |
| resumo | 234.683 | 251.328 | 216.244 | 13.96 | 302.477 | 1680.266 | 254.786 | 84.84 | 28.0 |

### Recursos API (controle → TO-BE)

| Rota | CPU s | CPU % núcleo | RSS pico MiB |
|---|---|---|---|
| health | 0.11 → 0.1 | 41.18 → 40.35 | 43.42 → 43.27 |
| reunioes | 6.41 → 5.89 | 40.8 → 39.62 | 124.98 → 124.72 |
| dashboard | 7.7 → 7.82 | 31.28 → 30.3 | 191.98 → 192.6 |
| piaps | 3.43 → 3.25 | 27.32 → 27.87 | 191.98 → 192.6 |
| escalonamentos | 1.53 → 1.49 | 31.98 → 29.99 | 192.1 → 192.01 |
| resumo | 3.02 → 2.02 | 25.5 → 29.89 | 194.35 → 194.38 |

### Recursos PostgreSQL (controle → TO-BE)

| Rota | Amostras | CPU média % | CPU pico % | Memória pico MiB |
|---|---|---|---|---|
| health | 0 → 0 | N/D → N/D | N/D → N/D | N/D → N/D |
| reunioes | 7 → 6 | 163.8 → 162.02 | 172.47 → 166.32 | 658.2 → 682.9 |
| dashboard | 11 → 11 | 155.92 → 158.38 | 163.99 → 175.34 | 732.4 → 753.1 |
| piaps | 5 → 5 | 147.72 → 153.52 | 153.44 → 163.81 | 734.6 → 753.1 |
| escalonamentos | 1 → 2 | 164.96 → 156.03 | 164.96 → 160.9 | 733.4 → 753.8 |
| resumo | 5 → 2 | 292.75 → 153.9 | 622.1 → 157.56 | 745.4 → 755.9 |

O resumo melhorou p50 13,96% frente ao controle, PIAPS 7,90%, reuniões 4,70%. Dashboard regrediu 1,39% no p50 e 25,58% no p95; escalonamentos regrediu 4,05% e 8,75%. Não há redução universal de latência HTTP. Health não usa índices adicionais; sua variação ilustra ruído do ambiente. A melhoria de p95 do resumo (84,84% vs controle; 15,77% vs histórico) é afetada pelos outliers da rodada controle (p95 1.680 ms) e não deve ser atribuída integralmente aos índices. O SQL local mostra redução robusta de blocos para as consultas alvo, mas os endpoints executam dezenas de conexões/consultas sem pooling; permanece gargalo estrutural da API, fora desta issue.

O monitor Docker amostra ~2 s; health não tem amostra completa, escalonamento/resumo têm poucas. CPU API é percentual de um núcleo e CPU Docker pode exceder 100%. Memória Docker inclui buffers/cache de todas as bases do contêiner, não RSS exclusivo do clone. Rodadas sequenciais, não alternadas; sem controle de cache frio, efeitos de ordem e variabilidade do host. O candidato anterior aqueceu o clone. A comparação é evidência desta execução, não garantia de ganho em produção. Não medimos custo de escrita nem concorrência; oito índices aumentam custo de INSERT/UPDATE, WAL e espaço.

### Validação funcional

Todas as 180 respostas finais equivalem à primeira resposta medida de cada rota tanto do AS-IS histórico quanto do controle local, com comparação profunda de tipos, chaves, valores e ordem dos arrays (excluídos somente metadados voláteis no topo: tempo_ms, ultimaRequisicaoEm, consultasAcumuladas e consultas_sql; este último validado separadamente pelo contador da benchmark). 100% sucesso HTTP. A comparação inclui respostas completas, não apenas estrutura. Escopo são os seis cenários medidos, não todas as combinações de filtros, datas, erros ou conjuntos de dados. `equivalencia-http.csv` contém 360 comparações. O checksum das tabelas continuou idêntico após HTTP. Estatísticas reais `uso-indices.log` confirmam scans nos oito índices; não é contador isolado por consulta, inclui a janela desde reaplicação. Os planos EXPLAIN discriminam o uso.

## Reprodução

No ambiente exclusivo com banco original carregado e sem clone preexistente, SDK .NET/runtime 8, Docker e Python 3 (ou configurar PATH/DOTNET_ROOT locais): 

```bash
docker compose start pgr-postgres
bash docs/benchmark/to-be/database/reproduzir.sh /tmp/issue3-nova-coleta
```

O script cria clone, compila Release, roda controle SQL e HTTP, valida migration/rollback/reaplicação e mede TO-BE SQL e HTTP. Não derruba nem substitui banco pré-existente: se clone existir, falha. Para reutilizar o clone existente em ambiente dedicado, executar os scripts individuais em novo diretório respeitando estado inicial (15 índices); **não rodar rollback na base original**. Comparação gerada por comparar.py. O SQL e HTTP históricos ficam intactos. O clone otimizado foi mantido para revisão, o processo API de testes foi encerrado.

## Recomendações futuras (não implementadas)

- Serjão: eliminar N+1, pooling desabilitado e conversões repetidas; coordenar consultas em lote e contratos. Usar ORDER BY explícito para resultados com LIMIT e arrays que exigem ordem determinística.
- Avaliar FK autorreferencial de escalonamento, estratégia de integridade polimórfica de comentários, consistência planta/reunião, domínios CHECK, tipos numéricos de metas/overrides e fuso horário. Validar necessidade e dados históricos antes de qualquer remodelagem.
- Medir escrita, concorrência, durabilidade, cache frio controlado e distribuição de parâmetros antes de afirmar ganhos em produção. Reavaliar índices após mudança de workload.

**Entrega para revisão:** migration/rollback testados, 424.425 registros preservados, 14 consultas × 6 planos finais e seis rotas medidas. Não houve alteração de API, remodelagem, aplicação de migration no original nem merge. Nenhum impedimento à execução; regressões HTTP e condições descritas exigem revisão técnica, não foram ocultadas.
