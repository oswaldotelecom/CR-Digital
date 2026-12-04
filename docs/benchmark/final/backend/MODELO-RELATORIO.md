# Benchmark definitivo — AS-IS × TO-BE (modelo)

**Status:** NÃO EXECUTADO. Preencher exclusivamente após autorização e coleta real.
**Revisão:** Clarinha / Tech Lead.
**Perfil:** [backend-control ou integrated; relatório separado por perfil]

## Rastreabilidade e condições

| Campo | Evidência real |
|---|---|
| Data, executor, autorização | Pendente |
| SHA legado / SHA TO-BE / hashes DLL | Pendente |
| SO, hardware, CPU/RAM/swap e recursos Docker VM (se Windows) | Pendente |
| Plataforma, método CPU/RSS/working set, transporte Docker | Pendente |
| Runtime, SDK, Npgsql, imagem DB | Pendente |
| Base original/otimizada, inventário e checksums | Pendente |
| Concorrência, aquecimento, amostras, rodadas | Pendente |
| Estado inicial de cache, workloads concorrentes, ordem | Pendente |
| Logs e artefatos da execução | Pendente |

## Métricas comparativas (mediana das rodadas)

Repetir tabela para concorrência 1 e 4, por perfil. Dados não disponíveis permanecem N/D, nunca zero por conveniência. Identificar rota e parâmetros, p50/p95/p99 em ms, saída e sucesso em req/s.

| Rota | p50 AS/TO | p95 AS/TO | p99 AS/TO | RPS AS/TO | Erros % AS/TO | SQL/req AS/TO | Ganhos % |
|---|---|---|---|---|---|---|---|
| /health | — | — | — | — | — | — | — |
| /api/reunioes | — | — | — | — | — | — | — |
| /api/dashboard/1 | — | — | — | — | — | — | — |
| /api/piaps | — | — | — | — | — | — | — |
| /api/escalonamentos | — | — | — | — | — | — | — |
| /api/reunioes/1/resumo | — | — | — | — | — | — | — |

| Rota | CPU API s/% AS/TO | RSS pico MiB AS/TO | CPU DB s/% AS/TO | Mem DB pico MiB AS/TO | Ganhos % |
|---|---|---|---|---|---|
| /health | — | — | — | — | — |
| /api/reunioes | — | — | — | — | — |
| /api/dashboard/1 | — | — | — | — | — |
| /api/piaps | — | — | — | — | — |
| /api/escalonamentos | — | — | — | — | — |
| /api/reunioes/1/resumo | — | — | — | — | — |

## Integridade e equivalência

- Dados antes/depois: pendente.
- Índices antes/depois: pendente.
- Respostas e status, divergências, erros e cobertura SQL: pendente.
- Resultados individuais e dispersão entre rodadas: pendente.
- Limitações e regressões: pendente.
- Parecer técnico, riscos, conclusão: pendente.

Nenhuma estimativa preenche este modelo.
