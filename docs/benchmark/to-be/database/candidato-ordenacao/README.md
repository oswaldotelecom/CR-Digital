# Alternativa experimental rejeitada

Primeira avaliação utilizou índice de comentários `(entidade_tipo, entidade_id, criado_em DESC)`. Todas as 180 respostas HTTP tiveram status 200, porém o resumo da reunião 1 devolveu os mesmos comentários em ordem inversa, pois o SELECT legado não possui ORDER BY. O controle retornou IDs 5518, 24443; o candidato, 24443, 5518. As 30 respostas de resumo divergiram na comparação estrita (150/180 equivalentes). Conteúdo dos comentários idêntico quando ordenado por ID.

Foi executado rollback do candidato e substituição por índice composto de duas colunas, preservando filtro e deixando o sort explícito das consultas PIAP a cargo do PostgreSQL. Nenhuma alteração no legado. Os resultados aqui são evidências reais do experimento **rejeitado**, não as métricas da entrega final. A migration candidata é um arquivo documental (não executar).
