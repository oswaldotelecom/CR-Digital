# AS-IS frontend — CR Digital — issue #4

**Responsável:** Dudu | **Destinatários:** Clarinha e Tech Lead | **Data:** 04/12/2026.

## Referência e conclusão

- Baseline: `42540047c640d51b40fd97557a9b8c01249ab1ec` (tag `baseline-legado`).
- Base da branch: develop, `6a617ef11ca85ce3202e519338b6000863130699`.
- Branch independente: `docs/issue-4-frontend-as-is`.
- Fontes: README.md, docs/use-cases.md, docs/agents/README.md, legado/README.md, legado/*.cs, legado/Legado.csproj, sql/schema.sql e issue #4.
- **Não existe interface gráfica no legado versionado.** O inventário completo da tag contém apenas servidor console/HTTP .NET 8, SQL, massa e scripts; não há projeto web cliente, HTML, CSS, Angular, Razor ou recursos gráficos. O gerenciador HTTP retorna JSON inclusive no erro de raiz (GET /: 404). Todos os seis endpoints reais foram exercitados com sucesso.
- Não há prints de telas originais a produzir; não foram fabricadas telas nem imagens de substituição. O inventário de arquivos e log HTTP são evidências verificáveis. A conclusão refere-se ao legado fornecido, não a eventual sistema industrial externo.
- Nenhuma mudança no legado, massa original ou tag.

## Inventário funcional e usabilidade

| Interface disponível | Capacidade real | Limitação para o usuário |
|---|---|---|
| Console do processo | Informa inicialização na porta 3300 | Não permite interação operacional |
| GET /health | Disponibilidade do serviço e banco | Diagnóstico técnico, sem interface de estado amigável |
| GET /api/reunioes | Listagem JSON, filtros por planta, nível e turno | Sem tabela visual, navegação, ordenação configurável, seletor de plantas ou paginação |
| GET /api/dashboard/:plantaId | Snapshots e detalhes dos quatro KPIs | Sem gráficos, semáforos visuais, seletor temporal ou visão multiplantas |
| GET /api/reunioes/:id/resumo | Participantes, pilares, indicadores, planos, PIAPS e comentários agregados | Sem ata visual, navegação entre seções, execução de reunião ou timer interativo |
| GET /api/piaps | Problemas, impacto, ação imediata, prioridade, status e histórico | Sem triagem visual, formulário, atualização ou pedido de suporte |
| GET /api/escalonamentos | Origem, destino, motivo e vínculo com evento anterior | Sem timeline interativa ou navegação direta ao problema |

Não é possível avaliar responsividade, acessibilidade de interface, número de cliques ou satisfação de usuários no AS-IS: não há UI. Marcar esses critérios como não aplicáveis, não como zero.

## Limitações dos contratos — inspeção estática e confirmação HTTP

- O servidor aceita exclusivamente GET (outros métodos recebem 405); a abertura/encerramento de reunião, presença, cronômetro, PIAP, suporte, escalonamento, planos, override e reprocessamento descritos nos casos de uso não têm operação de escrita exposta.
- Reuniões: limite fixo de 12, ordenação por ID crescente. Parâmetros plantaId, nivel e turno (A/B/C ou aliases). Sem filtro de período/status, ordenação configurável, offset/cursor ou contagem global: total representa itens retornados.
- PIAPS: limite 12 por ID; filtros status e top3. Comentários recentes limitados a cinco. Sem consulta individual, filtros por planta/data e paginação. Filtrar apenas o resultado no cliente não cobre o histórico.
- Escalonamentos: limite 15 por ID; filtros nivelOrigem/nivelDestino; sem consulta individual, paginação ou garantia de que a coleção contém a cadeia completa de um problema.
- Dashboard: consulta uma planta, dez snapshots por padrão; dias aceita 1–30 e altera LIMIT, não estabelece intervalo cronológico exato. Não agrega plantas nem oferece seletor de período arbitrário.
- Sem endpoint de catálogo de plantas/pessoas, planos de ação globais ou indicadores independentes. Planos aparecem no resumo de reunião; modelo atual não possui FK direta plano_acao → piap.
- Respostas: envelopes com itens/total, snapshots ou agregados de resumo; não são arrays uniformes. Tratar vazio HTTP 200 e inexistência HTTP 404 distintamente. Exemplo real: filtro plantaId=999999 retornou itens vazios; reunião inexistente retornou 404.
- CORS: implementação HTTP não configura cabeçalhos CORS e permite somente GET, não OPTIONS; é necessário alinhar proxy/origem única ou política no novo backend. Constatação estática, não teste de navegador.
- Autenticação, autorização, notificações e persistência de interações não estão especificadas nos contratos disponíveis. Não pressupor suporte.
- Metadados tempo_ms e consultas_sql ajudam diagnóstico, não equivalem ao tempo percebido na futura interface.

## Ambiente e protocolo

Servidor legado executado do artefato .NET 8 previamente compilado pelo provisionamento, com PORT=3300 e configuração padrão local (PostgreSQL na porta 55432). Fonte versionada conferida contra a tag; o artefato pré-existente não teve proveniência binária comprovada por rebuild nesta coleta. Banco existente iniciado pelo script de provisionamento; sem regeneração, truncamento ou otimização. A contagem real das 14 tabelas e hashes dos CSV originais estão em ambiente.txt. Não foi comprovada igualdade linha a linha entre banco e CSV. Host Debian 13, limite de CPU 4 cores e memória 16 GiB, PostgreSQL 16.16, SDK 8.0.428, runtime 8.0.34, Npgsql 8.0.6 conforme projeto.

- Uma sequência de GETs, concorrência 1, uma amostra por caso, localhost, timeout 120 s, sem cache forçado/limpo. Processo recém-iniciado, banco preexistente, caches progressivamente aquecidos; sem alegação de ensaio cold-cache ou benchmark estatístico.
- A coleta usa apenas dados sintéticos e registra metadados/contagens em vez de payloads de pessoas.
- Executar novamente com banco e legado já disponíveis: `DOTNET=/caminho/dotnet bash docs/benchmark/as-is/frontend/coletar.sh`. BASE_URL é opcional (default localhost:3300). Não executar sobre evidências originais sem preservá-las: o script sobrescreve os logs.
- Tempos observados no http.txt são uma amostra diagnóstica, não SLA nem comparação de performance.

## Critérios AS-IS × TO-BE

| Critério | AS-IS comprovado | TO-BE / aceite proposto |
|---|---|---|
| Disponibilidade | GET /health 200 JSON | Estado de erro e recuperação quando necessário |
| Listagem | 12 itens, HTTP 200 | Mesmos registros e campos relevantes, tabela legível |
| Filtro | planta 1 e N1, 12 itens | Filtro equivalente, sem simular consulta completa |
| Vazio | plantaId=999999: 200, zero itens | Mensagem de ausência de registros sem confundir com erro |
| Carregamento | Sem UI | Estado de carregamento e prevenção de requisições redundantes |
| Erro | Reunião inexistente: 404 | Mensagem compreensível e opção de retorno/retry conforme contexto |
| Dashboard | 10 snapshots, quatro KPIs previstos | Se entrar em escopo aprovado, exibir valores e semáforos sem alterar regra |
| Resumo | Dados agregados da reunião 1 | Se aprovado, preservar identificação e dados relacionados |
| PIAPS | 12 registros e dados de prioridade | Se aprovado, preservar flags e rastreabilidade |
| Escalonamentos | 15 eventos | Se aprovado, preservar níveis, motivo e vínculos |
| Navegação | URLs manuais | Layout, menu e navegação dentro do escopo da issue |
| Acessibilidade | Não aplicável | Teclado, foco, textos de estado, contraste, semáforos não dependentes só de cor |
| Responsividade | Não aplicável | Validar desktop e viewport estreito, sem perda de operações essenciais |
| Desempenho | Uma amostra HTTP por consulta | Repetir sequência, dados e condições equivalentes; medir API e renderização separadamente |

Na próxima fase, repetir os mesmos GETs e comparar HTTP, chaves, IDs, valores e contagens, ignorando apenas metadados voláteis de tempo. Validar também loading, vazio e erro em testes de frontend. Não estabelecer meta numérica de latência sem aprovação/amostras repetidas. A issue #4 autoriza futuramente estrutura Angular e listagem de reuniões; os demais módulos são critérios de preservação de contratos, não autorização para implementar telas extras.

## Artefatos

- inventario.txt: árvore da tag, referências e linhas de código verificáveis.
- ambiente.txt: versões, recursos, contagens e hashes.
- http.txt: execução real de consultas, códigos HTTP, MIME, contagens e duração.
- coletar.sh: reprodução da coleta.

**Gate:** AS-IS entregue para revisão. Angular, Dockerfile, testes de frontend e TO-BE não iniciados. Aguardar aprovação do Tech Lead e alinhamento com Clarinha.
