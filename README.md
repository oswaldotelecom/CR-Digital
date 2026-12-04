# Caso Técnico — Sistema de Rotinas Industriais (CR Digital)

Este repositório contém o ambiente e a especificação para o desafio técnico de modernização do CR Digital, módulo de gestão de rotinas e excelência operacional industrial.

O sistema simula rituais de governança operacional de plantas industriais, cobrindo reuniões N1–N5, controle de presença, cronometragem por pilares operacionais, monitoramento de quatro indicadores industriais (Delay, Speed Loss, Waste e OEE), apontamento de anomalias (PIAPS), escalonamento hierárquico rastreável e acompanhamento de planos de ação.

> **Importante:** Todos os dados contidos neste repositório são fictícios e gerados sinteticamente para fins de avaliação técnica, não representando informações nem código proprietário.

## Resultado da modernização — entrega v1.0.0

- Backend ASP.NET Core .NET 10, seis contratos de leitura; frontend Angular, cinco telas; PostgreSQL 16, oito índices adicionais com migrations reversíveis.
- Evidências anteriores: [55 testes de backend](docs/integracao/docker/backend/tests.log), [39 comparações de regressão](docs/integracao/docker/backend/regression.log), [11 testes de frontend](docs/benchmark/to-be/frontend/entrega-final/testes.log) e [validação de integridade do banco](docs/integracao/database/crlf/homologacao/validacao-final.log).
- Benchmark definitivo de 04/12/2026: 28.800 requisições medidas, zero erros observados; redução de 98,34% no tempo acumulado das fases e de 94,42% nas consultas SQL. Aceleração de 49,2× no controle e 77,4× no cenário integrado.
- [Relatório final de desempenho](docs/benchmark/final/backend/RELATORIO-FINAL-BENCHMARK.md) · [CSV consolidado](docs/benchmark/final/backend/benchmark-evidencias.csv) · [Decisões técnicas](backend/DECISOES.md) · [Instruções de execução e testes](frontend/README.md) · [Backend](backend/README.md).
- Limites: exclusividade contínua da máquina não verificada; percentis agregados são médias dos resumos; o CSV não prova equivalência semântica. Riscos residuais de runtime/build estão registrados no [parecer do frontend](docs/benchmark/to-be/frontend/entrega-final/README.md). A entrega é um desafio técnico de consulta, não uma certificação para produção; autenticação/autorização de produção não faz parte dos seis requisitos oficiais.


---

## 1. Conteúdo do Repositório

- `docker-compose.yml`: Orquestração do banco de dados relacional PostgreSQL 16 no serviço `pgr-postgres`, com banco `pgr_teste`, usuário `pgr_dev`, senha `pgr_dev_password` e porta mapeada via `PGR_DB_PORT` (padrão: `55432`).
- `sql/schema.sql`: Definição estrutural das tabelas e relacionamentos do banco de dados inicial.
- `sql/dados/`: Massa de dados sintéticos em formato CSV com volume expressivo para teste de carga.
- `scripts/gerar-dados.js`: Gerador autônomo de dados mock em Node.js (sem dependências externas), com suporte a semente determinística (ex.: `SEED=20261130 node scripts/gerar-dados.js`).
- `scripts/carga.sh`: Script automatizado para Linux/macOS que inicializa o container, aguarda prontidão do banco, aplica o esquema e executa a carga de dados.
- `scripts/carga.ps1`: Script equivalente para Windows PowerShell com as mesmas etapas automatizadas de carga.
- `legado/`: Implementação de referência funcional existente, executando na porta `3300`, útil para inspecionar os contratos de dados e o comportamento esperado.
- `docs/use-cases.md`: Especificação aprofundada dos casos de uso, regras de negócio e jornadas operacionais do CR Digital.

---

## 2. Como Executar o Ambiente

Para a solução modernizada (frontend Angular, API .NET 10 e PostgreSQL otimizado), consulte as [instruções integradas](frontend/README.md#integração-via-docker-compose) e o [parecer de homologação do frontend](docs/benchmark/to-be/frontend/entrega-final/README.md). As instruções abaixo preservam o ambiente de referência legado.

### Pré-requisitos
- Docker e Docker Compose v2 instalados e em execução (suporte a `up --wait`).
- Node.js (versão 20 ou superior).
- .NET 8 SDK para compilar e executar a aplicação de referência existente em `legado/`.

### Inicialização e Carga (Linux / macOS / WSL)

```bash
# 1. Subir o banco e carregar os CSVs versionados, sem regenerar a massa
PGR_DB_PORT=55432 ./scripts/carga.sh

# 2. Compilar e iniciar a aplicação de referência .NET 8 (porta padrão: 3300)
dotnet build legado/Legado.csproj
PORT=3300 dotnet run --project legado
```

### Inicialização e Carga (Windows PowerShell)

```powershell
# 1. Configurar a porta e carregar os CSVs versionados, sem regenerar a massa
$env:PGR_DB_PORT = "55432"
.\scripts\carga.ps1

# 2. Compilar e iniciar a aplicação de referência .NET 8
$env:PORT = "3300"
dotnet build .\legado\Legado.csproj
dotnet run --project .\legado
```

### Solução de problemas no Windows — CSVs CRLF

**LF** (Line Feed, byte `0A` ou `\n`) é a quebra de linha típica de Linux/macOS. **CRLF** (Carriage Return + Line Feed, bytes `0D 0A` ou `\r\n`) é comum no Windows. Os dois formatos representam o fim de uma linha, mas misturá-los em um mesmo fluxo de importação pode fazer o PostgreSQL interpretar uma quebra como parte inválida do registro.

Na homologação Windows, a importação dos CSVs apresentou falha associada a terminações CRLF. A conversão para LF resolveu o problema. A causa provável é a mistura de terminações CRLF dos CSVs (por exemplo, após checkout com `core.autocrlf=true`) e LF dos comandos SQL e do terminador `\.` no fluxo `COPY FROM STDIN` do psql.

A solução definitiva é a regra `/sql/dados/*.csv text eol=lf` no arquivo `.gitattributes`, que fixa os CSVs em LF mesmo com conversão automática do Git, sem mudar as regras de outros arquivos. O inicializador também normaliza CRLF em memória como defesa para cópias anteriores, sem reescrever os arquivos.

Em instalações existentes, atualize primeiro para a revisão que contém a correção e preserve o volume Docker atual. Em seguida:

```powershell
# Confira primeiro que não existem mudanças de dados locais a preservar.
git status --short -- sql/dados
git ls-files --eol -- sql/dados
```

Se o checkout ainda mostrar `w/crlf` ou `w/mixed`, e você tiver confirmado que não existem alterações locais de conteúdo, normalize apenas os terminadores com Node.js (não use o gerador):

```powershell
node -e "const fs=require('node:fs');const p='sql/dados/';for(const f of fs.readdirSync(p).filter(x=>x.endsWith('.csv'))){const s=fs.readFileSync(p+f,'utf8');const n=s.replace(/\r\n/g,'\n');if(n!==s)fs.writeFileSync(p+f,n,'utf8')}"
git ls-files --eol -- sql/dados
git diff --exit-code HEAD -- sql/dados
# Prossiga somente se não houver diferenças (exit code 0).
.\scripts\carga.ps1
docker compose ps
```

O esperado é `i/lf`, `w/lf`, `attr/text eol=lf`, nenhuma alteração de conteúdo no Git e a mensagem `OK: 14 tabelas, 424425 registros, oito indices aprovados`. A carga é reaplicável; não execute `TRUNCATE`, `docker compose down -v` ou `gerar-dados.js` para corrigir a falha. Em qualquer divergência de conteúdo, preserve os arquivos e consulte o Tech Lead. Veja também [validação do PostgreSQL](docs/integracao/database/README.md) e [evidências da correção CRLF](docs/integracao/database/crlf/README.md).

---

## 3. Contratos da API de Referência

A aplicação disponibiliza os seguintes endpoints de consulta na porta configurada (padrão `3300`):

- `GET /health` — Verificação de integridade operacional do serviço e conexão com o banco.
- `GET /api/reunioes` — Listagem de reuniões cadastradas (suporta filtros opcionais `?plantaId=<id>` e `?nivel=<N1..N5>`), com resumo de presença, PIAPS e planos em aberto.
- `GET /api/dashboard/:plantaId` — Painel com snapshots e detalhamento dos 4 KPIs da planta (Delay, Speed Loss, Waste, OEE), incluindo metas, overrides, acumulados e semáforo.
- `GET /api/piaps` — Listagem de anomalias operacionais (PIAPS) com autor, cadeia de escalonamento e comentários.
- `GET /api/escalonamentos` — Listagem da trilha de escalonamentos N1→N5 com vínculo ao registro anterior (`campo_escalonado_id`) e resumo do PIAP.
- `GET /api/reunioes/:id/resumo` — Síntese completa de uma reunião (dados cadastrais, lista de presença, pilares com cronômetro, indicadores, planos de ação, anomalias e comentários).

Exemplo de verificação rápida:

```bash
curl http://localhost:3300/health
curl http://localhost:3300/api/reunioes
curl http://localhost:3300/api/dashboard/1
curl http://localhost:3300/api/piaps
curl http://localhost:3300/api/escalonamentos
curl http://localhost:3300/api/reunioes/1/resumo
```

Consulte o documento `docs/use-cases.md` para a descrição detalhada das regras e fluxos de cada funcionalidade.

---

## 4. O Desafio Técnico

A implementação atual na pasta `legado/` foi construída de forma direta e sem otimizações, apresentando consultas ineficientes ao banco, alta complexidade e lentidão no processamento.

Sua missão é desenvolver uma nova solução de backend que substitua a aplicação de referência, atendendo aos seguintes requisitos:

1. **Stack Tecnológica:**
   - Escolha livre entre **.NET 10 LTS (C#)** ou **Node.js (TypeScript)** para o backend. A aplicação de referência existente em `legado/` usa .NET 8; caso escolha C#, a nova solução deve mirar .NET 10 LTS.
2. **Escopo de Interface (Frontend):**
   - Opcional para candidatos com foco exclusivo em backend.
   - Obrigatório para candidatos com foco em fullstack ou frontend (construir interface que consuma os endpoints ou simule as interações do CR Digital).
3. **Eficiência e Performance:**
   - Estruturar consultas ao banco de dados e agregações de forma rápida e escalável, mitigando tempos de resposta elevados e sobrecarga no PostgreSQL.
4. **Testes Automatizados:**
   - Suíte de testes unitários cobrindo as regras de negócio centrais e tratamento de erros é obrigatória. Testes de integração são recomendados.
5. **Documentação de Decisões:**
   - Inclua um arquivo `DECISOES.md` (ou seção dedicada no README da sua solução) explicando as escolhas técnicas, estratégias de otimização adotadas e trade-offs avaliados.
6. **Critérios de Entrega:**
   - Forneça instruções claras e reproduzíveis para compilação, execução da aplicação e execução dos testes automatizados.
