# TO-BE frontend — issue #4
Dudu | Revisão: Clarinha e Tech Lead | 04/12/2026.

> **Índice atual da entrega:** [parecer consolidado e evidências das cinco telas, testes Cloud/Windows e segurança](entrega-final/README.md) · [resumo técnico para recrutadores](entrega-final/RESUMO-TECNICO.md). O conteúdo abaixo registra a etapa inicial com API legada; não representa o estado atual do candidato Angular 22.

## Escopo e método (histórico)
Build Angular de produção, servido localmente na porta 4200 por proxy HTTP para API legada .NET 8 na porta 3300, PostgreSQL 16, sem alterações no legado ou massa. Chromium headless, Playwright, viewport 1440 × 1000, um worker, sessão de navegador nova por teste. Métricas medem tempo desde navegação até heading, saúde e painel visível; HTTP desde evento request até response (cabeçalhos). Uma amostra por tela, cache não controlado, sem carga concorrente. Não é benchmark estatístico nem SLA. A consulta health acontece uma vez por abertura; cada tela consulta um endpoint, não faz N+1. Os testes de erro usam interceptação HTTP exclusivamente no ambiente de testes; nenhuma operação de escrita ou funcionalidade simulada de produção.

## Evidências
- dashboard.png, reunioes.png, resumo.png, piaps.png, escalonamentos.png: capturas reais do build consumindo API legada.
- metricas.jsonl: tempos observados, URLs, status e contagem de requisições.
- build.txt: saída do Angular CLI com tamanho inicial e lazy chunks; transfer size estimado pelo build, não medição de rede.
- testes.txt: execução automatizada da suíte.
- ambiente.txt: versões, recursos, volumes e tamanho total do diretório servido.
- Reprodução: instruções em frontend/README.md; definir CHROMIUM_PATH e EVIDENCE_DIR para obter novas evidências em diretório separado.

## Comparação AS-IS × TO-BE
AS-IS não possui UI; comparação de latência de tela diretamente não aplicável. TO-BE oferece as cinco telas de consulta, navegação, filtros suportados, estados de carregamento/vazio/erro e retry. A API permanece a mesma, sem alegar ganho de performance do backend. O teste móvel verifica navegação a 390px e ausência de overflow horizontal do documento; não é auditoria WCAG completa. Testes de integração abrangem componentes renderizados, serviço HTTP, filtros, navegação, abas e erros.

## Pendências da etapa inicial (histórico)
- API .NET 10 não disponível no momento da implementação; repetir a suíte e medições com API_TARGET apontando ao backend refatorado, com dados e condições equivalentes. Sem alegação de equivalência ou ganho até execução.
- Ausência de catálogo de plantas, paginação, filtros adicionais e campo formal de responsável PIAP mantém as limitações do AS-IS. Nenhuma alteração de contrato foi solicitada.
- Dockerfile fornecido; execução do container não validada nesta rodada.
- Não foi realizada auditoria completa de acessibilidade.

## Resultados observados na etapa inicial (histórico)
| Tela | Visível (ms) | HTTP funcional (ms) | GETs incluindo saúde |
|---|---:|---:|---:|
| Dashboard | 1138 | 795 | 2 |
| Reuniões | 1085 | 505 | 2 |
| Resumo | 573 | 309 | 2 |
| PIAPS | 1054 | 425 | 2 |
| Escalonamentos | 440 | 225 | 2 |

9 testes aprovados (15,9 s). Tamanho total do diretório servido: 291513 bytes. A execução inicial revelou NG0908 (configuração de change detection); corrigida com provideZonelessChangeDetection e confirmada por nova suíte completa.
