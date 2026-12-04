# Decisões técnicas — Issue #2

## Arquitetura e desempenho

- ASP.NET Core .NET 10 Minimal APIs: rotas pequenas e DI nativa, sem mediadores ou camadas artificiais. NpgsqlDataSource singleton: pool de conexões habilitado; serviço e contador por requisição são scoped, total cumulativo usa Interlocked.
- SQL parametrizado e consultas por conjunto. CTEs limitam o conjunto pai, agregações e JOINs carregam coleções relacionadas, evitando leitura por item. Consultas projetam apenas os campos necessários; PostgreSQL produz JSON para reduzir código de mapeamento.
- Listagens de reuniões, PIAPS e escalonamentos usam uma consulta cada; dashboard usa três, resumo sete, health uma. Quantidade não aumenta com o número de filhos.
- O relatório de resumo usa leituras independentes (sem transação de snapshot): como no legado, mudanças concorrentes de dados podem aparecer entre blocos. A massa do benchmark é estática. Se consistência transacional for requisito, avaliar com Tech Lead.
- Nenhum índice, migration, extensão, tuning ou alteração de esquema nesta entrega. A otimização de índices pertence a Cleitinho.
- Não usamos cache de resposta, tabelas inteiras em memória, nem dados fixtures para servir a API. Toda resposta é construída a partir do banco.
- Telemetria interna sem efeito no contrato foi removida (caches estáticos, rastreio recursivo apenas diagnóstico, consulta auxiliar de PIAPS no dashboard). Contagem SQL reflete comandos efetivamente enviados.

## Compatibilidade e limites

- Regra de OEE no resumo diverge do dashboard no legado; preservada e coberta por testes. Também preservamos o parsing numérico histórico (inclusive interpretação de vírgula pela cultura invariável); alteração futura exige decisão explícita.
- A documentação funcional menciona meta no resumo, ausente no JSON original. Mantivemos o retorno praticado; meta consta no dashboard.
- Ordem explícita por ID em coleções sem ORDER BY original: reproduz a ordem da massa original e torna o retorno determinístico. Para medições e metas com várias linhas do mesmo período, selecionamos menor ID; equivale ao dataset utilizado, mas o legado não garante ordem em toda configuração física futura. Nos empates de comentários recentes, ID atua como desempate.
- IDs maiores que Int64 retornam HTTP 400 (o legado podia falhar por overflow/erro SQL); respostas internas não propagam detalhes de exceção de infraestrutura ao cliente. A API normaliza rotas conforme roteamento ASP.NET Core (não replica aceitar segmentos de caminho espúrios do roteador manual). São diferenças deliberadas de robustez fora do contrato funcional normal.
- **Decisão de homologação do Tech Lead (04/12/2026):** o endpoint `GET /health` do backend ASP.NET Core .NET 10 mantém intencionalmente o identificador `cr-digital-legado` no campo `servico`, inclusive no retorno de banco indisponível, para preservar a compatibilidade com o contrato original e seus consumidores. Essa nomenclatura não identifica a versão do runtime nem significa que o executável legado esteja em uso. A alteração do identificador foi cancelada; o backend homologado permanece integralmente preservado. Não foram solicitados novos testes específicos, pois não há mudança de código. A regra de GET apenas é preservada, sem fornecer endpoints de mutação.
- Modelos de documentação são separados das projeções JSON; a regressão estrita protege contra divergências. OpenAPI inclui parâmetros, schemas e códigos de erro gerais.

## Próximos passos (fora desta entrega)

Após revisão da Clarinha e aprovação final do Tech Lead: considerar melhorias de contratos incompatíveis, consistência transacional, aplicação dos índices do Cleitinho e testes de concorrência/endurance. Nenhum merge ou encerramento da issue realizado pelo agente.
