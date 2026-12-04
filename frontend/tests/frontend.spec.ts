import {test,expect} from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
const out=process.env.EVIDENCE_DIR;
for(const [route,title,file] of [
 ['/dashboard','Visão operacional','dashboard'],['/reunioes','Reuniões de rotina','reunioes'],['/reunioes/1/resumo','Resumo da reunião #1','resumo'],['/piaps','PIAPS','piaps'],['/escalonamentos','Escalonamentos','escalonamentos']
]){
 test('integração real: '+title,async({page})=>{
  const responses:{url:string,status:number,ms:number}[]=[];const starts=new Map();
  page.on('request',r=>{if(/\/api\/|\/health$/.test(r.url()))starts.set(r,Date.now())});
  page.on('response',r=>{if(starts.has(r.request()))responses.push({url:new URL(r.url()).pathname+new URL(r.url()).search,status:r.status(),ms:Date.now()-starts.get(r.request())})});
  const start=Date.now();await page.goto(route);
  await expect(page.getByRole('heading',{name:title,exact:true})).toBeVisible();
  await expect(page.getByText('Disponível',{exact:true})).toBeVisible();
  await expect(page.locator('.panel').first()).toBeVisible();
  await expect(page.locator('.state')).toHaveCount(0);
  const elapsed=Date.now()-start;
  expect(responses.filter(r=>r.url.startsWith('/api/'))).toHaveLength(1);
  expect(responses.every(r=>r.status===200)).toBeTruthy();
  if(out){fs.mkdirSync(out,{recursive:true});await page.screenshot({path:path.join(out,file+'.png'),fullPage:false});fs.appendFileSync(path.join(out,'metricas.jsonl'),JSON.stringify({route,elapsedMs:elapsed,requests:responses})+'\n')}
 });
}
test('navegação, filtros, estados e tratamento de falha',async({page})=>{
 await page.goto('/reunioes');await expect(page.getByText('Ver resumo →').first()).toBeVisible();
 await page.getByText('Ver resumo →').first().click();await expect(page.getByRole('heading',{name:/Resumo da reunião/})).toBeVisible();
 await page.getByRole('button',{name:'Participantes'}).click();await expect(page.locator('.record').first()).toBeVisible();
 await page.getByRole('link',{name:'← Reuniões'}).click();await page.getByLabel('Planta (ID)').fill('999999');
 await page.getByRole('button',{name:'Aplicar filtros'}).click();await expect(page.getByText('Nenhum registro encontrado')).toBeVisible();
 await page.route('**/api/reunioes*',async r=>{await new Promise(resolve=>setTimeout(resolve,500));await r.fulfill({status:500,body:'{}'})});
 await page.getByRole('button',{name:'Limpar'}).click();await expect(page.getByText('Carregando dados…')).toBeVisible();await expect(page.getByRole('alert')).toBeVisible();
 await page.unroute('**/api/reunioes*');await page.getByRole('button',{name:'Tentar novamente'}).click();await expect(page.getByText('Ver resumo →').first()).toBeVisible();
});
test('serviço HTTP transmite filtros e consulta somente GET',async({page})=>{
 await page.goto('/piaps');await expect(page.locator('.piap').first()).toBeVisible();
 await page.getByLabel('Top 3').selectOption('true');const response=page.waitForResponse(r=>r.url().includes('/api/piaps?top3=true'));
 await page.getByRole('button',{name:'Aplicar filtros'}).click();const r=await response;expect(r.request().method()).toBe('GET');expect(r.status()).toBe(200);
 const payload=await r.json();expect(payload.itens.every((p:{top3:boolean})=>p.top3)).toBeTruthy();
});
test('viewport móvel e navegação',async({page})=>{
 await page.setViewportSize({width:390,height:844});await page.goto('/dashboard');await expect(page.locator('.kpi').first()).toBeVisible();
 await page.getByRole('button',{name:'Alternar menu'}).click();await page.getByRole('link',{name:'Reuniões',exact:false}).first().click();await expect(page.getByRole('heading',{name:'Reuniões de rotina'})).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
test('filtros de reunião e escalonamento, abas e 404',async({page})=>{
 await page.goto('/reunioes');await expect(page.getByText('Ver resumo →').first()).toBeVisible();
 await page.getByLabel('Planta (ID)').fill('1');await page.getByLabel('Nível').selectOption('N1');await page.getByLabel('Turno').selectOption('A');
 const meetings=page.waitForResponse(r=>r.url().includes('plantaId=1')&&r.url().includes('nivel=N1')&&r.url().includes('turno=A'));
 await page.getByRole('button',{name:'Aplicar filtros'}).click();expect((await meetings).status()).toBe(200);
 await page.goto('/reunioes/1/resumo');await expect(page.getByRole('button',{name:'Participantes'})).toBeVisible();
 for(const name of ['Participantes','Pilares','Indicadores','PIAPS','Planos de ação','Comentários','Visão geral']){
  await page.getByRole('button',{name,exact:true}).click();await expect(page.getByRole('heading',{name,exact:true})).toBeVisible();
 }
 await page.goto('/reunioes/999999999/resumo');await expect(page.getByText('Registro não encontrado.')).toBeVisible();
 await page.goto('/escalonamentos');await expect(page.locator('.event').first()).toBeVisible();
 await page.getByLabel('Nível de origem').selectOption('N1');await page.getByLabel('Nível de destino').selectOption('N2');
 const escalation=page.waitForResponse(r=>r.url().includes('nivelOrigem=N1')&&r.url().includes('nivelDestino=N2'));
 await page.getByRole('button',{name:'Aplicar filtros'}).click();const payload=await (await escalation).json();expect(payload.itens.every((e:{nivel_origem:string,nivel_destino:string})=>e.nivel_origem==='N1'&&e.nivel_destino==='N2')).toBeTruthy();
});
