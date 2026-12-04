# CR Digital — Relatório final de desempenho
**Data de execução:** 04/12/2026  |  **Responsável técnico:** Oswaldo Silva (Tech Lead)  |  **Versão:** 1.0
## 1. Resumo executivo
Os dois benchmarks produziram 28.800 requisições medidas, com 28.800 sucessos e nenhum erro registrado. O TO-BE reduziu o tempo acumulado das rotas em **98,34%** (60,3×) e as consultas SQL em **94,42%**. A modernização demonstrou ganhos nas seis rotas avaliadas, nas condições do ensaio. Não implica certificação de equivalência funcional nem garantia de desempenho em produção.
## 2. Ambiente e método
- Windows PowerShell 7.7; PostgreSQL 16 Alpine em Docker, porta publicada 55432; API na porta 3300. Builds Release: legado .NET 8 e TO-BE .NET 10. A verificação das DLLs foi bem-sucedida.
- Baseline: tag baseline-legado; TO-BE: HEAD utilizado no momento do teste. Os hashes exatos não constam do CSV e devem ser recuperados de environment.txt.
- Dois clones oriundos de pgr_teste: pgr_bench_original (15 índices) e pgr_bench_optimized (23 índices). O rollback dos oito índices adicionais foi restrito ao clone de controle.
- Perfil backend-control: ambas as versões usam o banco original com 15 índices; perfil integrated: AS-IS usa 15 índices e TO-BE usa 23. Assim o primeiro compara as implementações sob a mesma indexação e o segundo mede o efeito combinado.
- Três rodadas por perfil, concorrências 1 e 4, seis rotas e 200 requisições medidas por combinação e versão. Total: 144 linhas únicas de resumo, 24 grupos de execução e 28.800 requisições. O comando do coletor exibido prevê 12 aquecimentos, não incluídos na contagem medida.
- Os contêineres anteriores foram temporariamente parados; a porta 3300 foi liberada. O print registra PostgreSQL healthy e zero conexões adicionais antes do primeiro benchmark. Exclusividade contínua da máquina não foi aferida.
## 3. Resultados globais
| Indicador | AS-IS | TO-BE | Variação |
|---|---:|---:|---:|
| Requisições | 14.400 | 14.400 | 0,00% de redução |
| Sucessos | 14.400 | 14.400 | 0,00% de redução |
| Erros | 0 | 0 | — |
| Tempo acumulado | 9.814,59 s | 162,87 s | 98,34% de redução |
| Consultas SQL | 602.400 | 33.600 | 94,42% de redução |
| CPU API acumulada | 3.726,06 s | 89,47 s | 97,60% de redução |
| CPU PostgreSQL acumulada | 11.215,93 s | 191,23 s | 98,30% de redução |

O tempo acumulado é a soma de elapsed_s por rota e execução, não o tempo de relógio do benchmark completo. CPU representa segundos de CPU reportados pelo coletor, não consumo instantâneo.
## 4. Comparação por perfil
| Perfil | AS-IS (s) | TO-BE (s) | Aceleração | Redução |
|---|---:|---:|---:|---:|
| control | 4.884,24 | 99,18 | 49,2× | 97,97% |
| integrated | 4.930,35 | 63,69 | 77,4× | 98,71% |

Cada perfil teve 14.400 requisições, zero erros e redução de 301.200 para 16.800 consultas SQL. A aceleração adicional no integrado é consistente com o cenário de indexação otimizada; não é uma estimativa causal isolada dos índices (execuções separadas).
## 5. Latências por rota
As métricas abaixo são médias aritméticas dos percentis de seis resumos por rota e versão (três rodadas × duas concorrências), não percentis globais derivados de amostras individuais.

### control
| Rota | P50 AS-IS → TO-BE (ms) | P95 AS-IS → TO-BE (ms) | P99 AS-IS → TO-BE (ms) | Redução P95 | SQL/requisição AS-IS → TO-BE |
|---|---:|---:|---:|---:|---:|
| dashboard | 3.112,94 → 48,56 | 4.428,69 → 88,17 | 4.936,45 → 110,54 | 98,01% | 96,0 → 3,0 |
| escalonamentos | 593,71 → 6,97 | 800,90 → 19,38 | 941,23 → 29,66 | 97,58% | 20,0 → 1,0 |
| health | 28,62 → 4,15 | 46,96 → 8,88 | 61,80 → 15,11 | 81,09% | 1,0 → 1,0 |
| piaps | 1.552,28 → 20,30 | 2.224,26 → 39,31 | 2.499,46 → 49,47 | 98,23% | 45,0 → 1,0 |
| resumo | 913,24 → 43,66 | 1.336,56 → 78,76 | 1.527,56 → 101,58 | 94,11% | 28,0 → 7,0 |
| reunioes | 1.974,58 → 29,89 | 2.786,53 → 53,56 | 3.217,59 → 68,52 | 98,08% | 61,0 → 1,0 |

### integrated
| Rota | P50 AS-IS → TO-BE (ms) | P95 AS-IS → TO-BE (ms) | P99 AS-IS → TO-BE (ms) | Redução P95 | SQL/requisição AS-IS → TO-BE |
|---|---:|---:|---:|---:|---:|
| dashboard | 3.113,57 → 27,69 | 4.135,15 → 51,19 | 4.953,69 → 65,24 | 98,76% | 96,0 → 3,0 |
| escalonamentos | 658,13 → 7,84 | 1.017,33 → 19,72 | 1.179,71 → 31,60 | 98,06% | 20,0 → 1,0 |
| health | 33,47 → 4,32 | 56,74 → 8,46 | 75,22 → 16,68 | 85,10% | 1,0 → 1,0 |
| piaps | 1.650,65 → 13,19 | 2.423,61 → 30,12 | 2.753,78 → 41,93 | 98,76% | 45,0 → 1,0 |
| resumo | 894,21 → 30,84 | 1.271,20 → 53,56 | 1.519,88 → 70,64 | 95,79% | 28,0 → 7,0 |
| reunioes | 1.988,53 → 12,39 | 2.670,35 → 28,63 | 3.042,12 → 39,51 | 98,93% | 61,0 → 1,0 |

## 6. Concorrência e repetibilidade
| Perfil | Concorrência | AS-IS (s) | TO-BE (s) | Aceleração |
|---|---:|---:|---:|---:|
| control | 1 | 3.052,98 | 61,85 | 49,4× |
| control | 4 | 1.831,26 | 37,33 | 49,1× |
| integrated | 1 | 3.052,19 | 39,69 | 76,9× |
| integrated | 4 | 1.878,16 | 24,00 | 78,2× |

## 7. Evidências e reprodução
Fonte: benchmark-consolidado.csv (144 registros). O anexo benchmark-evidencias.csv preserva as métricas e relativiza os caminhos locais.
SHA-256 do CSV original: `32fdbfe5834709ae2e1e04f6233991cf0385c6827d04cf99df65c48f17c91997`.
Os prints mostram compilação, liberação da porta, comandos, parâmetros do runner e arquivos por rodada. O runner local identificado é docs/benchmark/final/backend/run_pair.ps1. O runner está versionado na revisão candidata `1029d3f89604686bc3d5feca4628f8e65aa2eda3` (a revisão exata usada na execução deve ser confirmada pelos metadados locais).
Com os clones preparados, variáveis LEGACY_DLL, TOBE_DLL, LEGACY_COMMIT, TOBE_COMMIT, CR_BENCH_ORIGINAL_DB e CR_BENCH_OPTIMIZED_DB configuradas, execute em diretórios novos (apenas se for necessária nova medição):
```powershell
$B = 'docs/benchmark/final/backend'; $Python = 'python'
& (Join-Path $B 'run_pair.ps1') -ExecuteApproved -Profile backend-control -Out (Join-Path $env:TEMP 'cr-control-repro') -Python $Python
& (Join-Path $B 'run_pair.ps1') -ExecuteApproved -Profile integrated -Out (Join-Path $env:TEMP 'cr-integrated-repro') -Python $Python
```
Preservar as pastas cr-final-control-01 e cr-final-integrated-01, com environment.txt, manifests, logs, requests.csv, summaries e evidências de integridade. Não publicar respostas brutas sem revisar seu conteúdo.
## 8. Conclusão e limites
**Execução de desempenho concluída**, com zero erros observados e cobertura SQL reportada para todas as 28.800 requisições. Os ganhos evidenciam redução do trabalho no banco e melhoria de latência. O CSV não demonstra sozinho igualdade semântica das respostas, integridade pós-execução, testes unitários ou aceitação de interface. Um print registra “divergências=False” para o primeiro perfil, mas os arquivos de comparação de ambos os perfis são necessários para uma conclusão funcional auditável.
Não foi verificada exclusividade contínua do ambiente; não há extrapolação para produção nem SLA formal. A entrega global do desafio (frontend, testes automatizados, DECISOES.md e instruções de execução) deve ser conferida separadamente conforme README do repositório.
Referência: [CR Digital — README](https://github.com/oswaldotelecom/CR-Digital/blob/main/README.md).
