#!/usr/bin/env node
'use strict';

// Bootstrap de desenvolvimento. Não regenera CSVs, não trunca tabelas.
// O mesmo fluxo é usado pelas entradas Bash e PowerShell.
const fs = require('node:fs');
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const root = path.resolve(__dirname, '..');
const specs = [
 ['planta','id,nome,codigo,ativa',12],
 ['pessoa','id,nome,email,cargo,planta_id',180],
 ['pilar','id,descricao,ordem',6],
 ['indicador','id,nome,unidade,meta,limite_verde,limite_amarelo',4],
 ['reuniao','id,planta_id,nivel,data_reuniao,dia_semana,inicio,fim,status,campo_timer_segundos,resumo_texto',20000],
 ['reuniao_usuario','reuniao_id,pessoa_id,presente,papel',80000],
 ['reuniao_pilar','reuniao_id,pilar_id,timer_segundos,observacao',120000],
 ['indicador_valor','id,planta_id,reuniao_id,indicador_id,periodo,real,acumulado,override_valor,origem,payload',64000],
 ['meta_indicador','id,planta_id,indicador_id,periodo,valor,tipo_periodo',64000],
 ['dashboard_snapshot','id,planta_id,periodo,delay,speed_loss,waste,oee,kpi_json,recalculado',12000],
 ['plano_acao','id,reuniao_id,planta_id,dono_id,descricao,prazo,status,semaforo,concluido',18000],
 ['piap','id,planta_id,reuniao_id,criado_por,problema,impacto,acao_imediata,top3,go_and_see,suporte_solicitado,status,criado_em',8000],
 ['escalonamento','id,piap_id,nivel_origem,nivel_destino,campo_escalonado_id,motivo,criado_em',13223],
 ['comentario','id,entidade_tipo,entidade_id,pessoa_id,texto,criado_em',25000]
];
const compose = ['compose','-f',path.join(root,'docker-compose.yml')];
if (process.env.PGR_COMPOSE_OVERRIDE) compose.push('-f',path.resolve(process.env.PGR_COMPOSE_OVERRIDE));
const run = (args, input) => {
 const p = spawnSync('docker',[...compose,...args],{cwd:root,input,stdio:[input===undefined?'inherit':'pipe','inherit','inherit']});
 if (p.error) throw p.error;
 if (p.status!==0) throw Error('Docker/PostgreSQL falhou: código '+p.status);
};
const read = filename => fs.readFileSync(path.join(root,filename),'utf8');
const emptyQuery = "SELECT count(*)=0 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f','S','i','I')";
function bootstrapSQL(empty) {
 const schema=read('sql/schema.sql');
 // A migration aprovada é a fonte única de DDL; a transação externa engloba carga e índices.
 const migration=read('sql/migrations/003_20261204_indice_performance.up.sql');
 const ddl=migration.split(/\r?\n/).filter(l=>l.startsWith('CREATE INDEX '));
 if (ddl.length!==8) throw Error('Migration aprovada deve conter exatamente oito CREATE INDEX.');
 const expected=ddl.map(l=>{
   const m=l.match(/^CREATE INDEX (\w+) ON public\.(\w+) \((.+)\);$/);
   if(!m) throw Error('DDL inesperada: '+l);
   return [m[1], 'CREATE INDEX '+m[1]+' ON public.'+m[2]+' USING btree ('+m[3]+')'];
 });
 const names=expected.map(([n])=>"'"+n+"'").join(',');
 const tables=specs.map(([n])=>"'"+n+"'").join(',');
 const sql=[
  'BEGIN;',
  'SELECT pg_advisory_xact_lock(20261204,3);',
  "SET LOCAL search_path = public, pg_catalog;",
  "DO $$ BEGIN IF ("+emptyQuery+") IS DISTINCT FROM "+(empty?'true':'false')+" THEN RAISE EXCEPTION 'Estado do banco mudou; execute novamente'; END IF; END $$;",
 ];
 if (empty) {
  sql.push('\\echo Inicializando esquema e CSVs versionados',schema);
  for (const [table,cols] of specs) {
   // COPY via stdin combina SQL e CSV; evite terminadores mistos em checkouts antigos.
   // Normaliza somente CRLF em memória, sem reescrever os arquivos de origem.
   const csv=read('sql/dados/'+table+'.csv').replace(/\r\n/g, '\n');
   sql.push('COPY public.'+table+'('+cols+") FROM STDIN WITH (FORMAT csv, HEADER true, NULL '');",csv.replace(/\r?\n$/, ''),'\\.');
  }
 } else sql.push('\\echo Banco existente: preservando dados, sem COPY');
 sql.push("DO $$ BEGIN IF (SELECT count(*) FROM pg_tables WHERE schemaname='public')<>14 OR (SELECT count(*) FROM pg_tables WHERE schemaname='public' AND tablename IN ("+tables+"))<>14 THEN RAISE EXCEPTION 'Esquema incompleto ou inesperado; nada sera alterado'; END IF; END $$;");
 for (const [table,,count] of specs) sql.push("DO $$ BEGIN IF (SELECT count(*) FROM public."+table+")<>"+count+" THEN RAISE EXCEPTION 'Massa inesperada em "+table+"; nada sera alterado'; END IF; END $$;");
 sql.push("SELECT count(*)=0 AS sem_indices FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relname IN ("+names+") \\gset",
  '\\if :sem_indices','\\echo Aplicando oito indices aprovados',...ddl,'\\else','\\echo Validando indices existentes sem recriar','\\endif');
 for (const [name,definition] of expected) sql.push("DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_index x JOIN pg_class c ON c.oid=x.indexrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relname='"+name+"' AND x.indisvalid AND x.indisready AND pg_get_indexdef(c.oid)='"+definition+"') THEN RAISE EXCEPTION 'Indice ausente ou divergente: "+name+"'; END IF; END $$;");
 sql.push('COMMIT;','\\echo OK: 14 tabelas, 424425 registros, oito indices aprovados');
 return sql.join('\n')+'\n';
}
try {
 run(['up','-d','--wait','--wait-timeout','120','pgr-postgres']);
 const psql=['exec','-T','pgr-postgres','psql','-X','-v','ON_ERROR_STOP=1','-U','pgr_dev','-d','pgr_teste'];
 const state=spawnSync('docker',[...compose,...psql,'-Atc',emptyQuery],{cwd:root,encoding:'utf8'});
 if(state.error) throw state.error;
 if(state.status!==0 || !['t','f'].includes(state.stdout.trim())) throw Error('Não foi possível consultar estado inicial: '+state.stderr);
 run(psql,bootstrapSQL(state.stdout.trim()==='t'));
} catch (error) { console.error('Inicialização interrompida:',error.message); process.exitCode=1; }
