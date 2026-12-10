import {test,expect} from '@playwright/test';
for(const [width,height] of [[1024,768],[768,1024],[1366,1024],[800,1280],[390,844],[360,800],[1440,900]]){
 test(`Accounting ${width}x${height}`,async({page})=>{
  await page.setViewportSize({width,height});
  await page.route('**/smartco/pos/rm/accounting/scope*',r=>r.fulfill({json:{company_id:1,company:'Restaurant test',journals:[{id:2,name:'Qonto test',currency:'EUR'}]}}));
  await page.route('**/smartco/pos/rm/accounting/report*',r=>r.fulfill({json:{company_id:1,journal_id:2,currency:'EUR',bank:[{id:3,date:'2026-01-01',amount:'10',reconciled:false}],invoices:[],note:'Lecture seule'}}));
  await page.goto('/');await page.getByRole('button',{name:'SmartCo Accounting',exact:true}).click();await page.getByRole('button',{name:'Charger les journaux Odoo'}).click();await page.getByLabel('Journal bancaire').selectOption('2');await page.getByLabel('Début').fill('2026-01-01');await page.getByLabel('Fin').fill('2026-01-31');await page.getByRole('button',{name:'Contrôler le journal et les factures'}).click();await expect(page.getByText('1 transactions visibles')).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width+1);
 });
}
