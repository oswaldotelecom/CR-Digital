import {test,expect} from '@playwright/test';
test('dashboard exibe quatro KPIs e gráficos do contrato',async({page})=>{
 await page.goto('/dashboard');
 await expect(page.locator('.kpi')).toHaveCount(4);
 for(const name of ['Delay','Speed Loss','Waste','OEE']){
  await expect(page.locator('.kpi').filter({hasText:name})).toBeVisible();
  await expect(page.getByRole('img',{name:'Histórico de '+name})).toBeVisible();
 }
 await expect(page.locator('.kpi svg polyline')).toHaveCount(4);
 await expect(page.getByRole('heading',{name:'Medições detalhadas'})).toBeVisible();
 await expect(page.locator('cr-badge .badge').filter({hasText:/VERDE|AMARELO|VERMELHO/}).first()).toBeVisible();
 const req=page.waitForResponse(r=>r.url().includes('/api/dashboard/1?dias=20'));
 await page.getByRole('combobox',{name:'Snapshots',exact:true}).selectOption('20');await page.getByRole('button',{name:'Consultar'}).click();
 const response=await req;expect(response.status()).toBe(200);
 await expect(page.locator('.kpi')).toHaveCount(4);
});
test('status e detalhes de PIAPS preservam consulta e histórico',async({page})=>{
 await page.goto('/piaps');await expect(page.locator('.piap').first()).toBeVisible();
 await page.getByLabel('Status').selectOption('ABERTO');
 const req=page.waitForResponse(r=>r.url().includes('/api/piaps?status=ABERTO'));
 await page.getByRole('button',{name:'Aplicar filtros'}).click();const res=await req;
 expect(res.status()).toBe(200);const data=await res.json();expect(data.itens.length).toBeGreaterThan(0);expect(data.itens.every((p:{status:string})=>p.status==='ABERTO')).toBeTruthy();
 await expect(page.locator('.piap').first()).toBeVisible();await page.locator('.piap details summary').first().click();
 await expect(page.getByRole('heading',{name:'Comentários',exact:true}).first()).toBeVisible();
 await expect(page.getByRole('heading',{name:'Escalonamentos',exact:true}).first()).toBeVisible();
});
