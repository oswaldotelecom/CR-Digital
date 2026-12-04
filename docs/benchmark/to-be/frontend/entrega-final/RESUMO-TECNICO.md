# CR Digital — resumo técnico para recrutadores

**Modernização de uma solução de gestão de rotinas industriais | Frontend Angular**

O desafio consistiu em construir uma interface web de consulta para uma API legada sem interface gráfica, preservando os contratos e os dados sintéticos existentes. A entrega integra a nova API .NET 10 ao PostgreSQL otimizado, compondo uma solução executável em Docker.

## Arquitetura e tecnologias

- Angular 22.3.2, Angular CLI 22.3.0 e TypeScript 6.0.3, componentes standalone, signals, rotas lazy, modelos tipados e componentes reutilizáveis.
- HttpClient centralizado e cancelamento de consultas anteriores. Layout responsivo com navegação lateral, estados de carregamento, vazio, erro e retry.
- Node 22.23.5 serve a SPA e encaminha as consultas HTTP à API pela rede Docker; PostgreSQL 16.16 e API .NET 10.0.15 na integração validada.
- Dockerfile multi-stage com bases fixadas por digest, runtime Alpine 3.25.0 e usuário não root. A etapa final não contém npm, npx ou as dependências de desenvolvimento.

## Funcionalidades entregues

| Tela | Funcionalidade |
|---|---|
| Dashboard | Quatro KPIs industriais (Delay, Speed Loss, Waste e OEE), históricos, gráficos e semáforos |
| Reuniões | Listagem, filtros por planta/nível/turno, participantes e indicadores de pendências |
| Resumo da reunião | Participantes, pilares, indicadores, PIAPS, planos de ação e comentários |
| PIAPS | Consulta de anomalias, filtros de status/Top 3 e histórico disponível |
| Escalonamentos | Trilha hierárquica com filtros de origem/destino e vínculos existentes |

A interface é somente leitura. Não foram criados endpoints, operações de escrita ou dados fictícios em substituição aos campos ausentes da API. As limitações de paginação e catálogo de plantas foram preservadas e documentadas.

## Validação e evidências

- Cinco telas homologadas visualmente; [capturas reais](README.md#cinco-telas--capturas-reais-cloud).
- Onze testes Playwright cobrindo as cinco telas, filtros, navegação, gráficos, responsividade, estados de erro e consultas GET. 11/11 aprovados em Cloud e no Windows do Tech Lead; os tempos são duração da suíte, não benchmark.
- Três contêineres integrados simultaneamente por rede interna Docker. Construção e instalação limpas comprovadas no Cloud.
- Auditorias npm do projeto e produção no Cloud com zero ocorrências; risco residual do npm global do builder e limites de cobertura do scanner no runtime permanecem documentados. Não se afirma segurança absoluta.

**Referências:** [README de execução](../../../../../frontend/README.md) · [parecer técnico e evidências](README.md) · [PR #12](https://github.com/oswaldotelecom/CR-Digital/pull/12) · [Issue #4](https://github.com/oswaldotelecom/CR-Digital/issues/4).

**Status:** candidato funcional `2e1b88c` homologado localmente; PR aberto, aguardando revisão e homologação final da squad. Nenhum benchmark definitivo ou merge realizado nesta etapa.
