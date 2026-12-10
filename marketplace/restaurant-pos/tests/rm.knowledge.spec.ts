import {test,expect} from '@playwright/test';
for(const [width,height] of [[1024,768],[768,1024],[1366,1024],[800,1280],[390,844],[360,800],[1440,900]]){
 test(`Sofia knowledge ${width}x${height}`,async({page})=>{
  await page.setViewportSize({width,height});
  await page.route('**/smartco/pos/ux45/configs*',r=>r.fulfill({json:{rows:[{id:2,name:'Restaurant test'}],truncated:false}}));
  await page.route('**/smartco/pos/csrf',r=>r.fulfill({json:{token:'test'}}));
  await page.route('**/smartco/pos/rm/knowledge/search',r=>r.fulfill({json:{schema:'smartco.restaurant.knowledge.context.v1',config_id:2,company_id:1,method:'bm25-extractive',documents:1,sources:[{attachment_id:12,title:'Procédure test',sha256:'a'.repeat(64),start:0,end:22,excerpt:'Fermeture de caisse',score:2}],answer_status:'excerpts_only',note:'Extraits uniquement'}}));
  await page.goto('/');await page.getByRole('button',{name:'Sofia',exact:true}).click();await page.getByLabel('Question documentaire').fill('fermeture caisse');await page.getByRole('button',{name:'Rechercher les sources'}).click();await expect(page.getByText('Fermeture de caisse',{exact:true})).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width+1);
 });
}
for(const [width,height] of [[1024,768],[768,1024],[1366,1024],[800,1280],[390,844],[360,800],[1440,900]]){
 test(`Creative campaign ${width}x${height}`,async({page})=>{
  await page.setViewportSize({width,height});const batch=(rows:object[])=>({rows,truncated:false});
  await page.route('**/smartco/pos/ux45/configs*',r=>r.fulfill({json:batch([{id:2,name:'Restaurant test'}])}));
  await page.route('**/smartco/pos/rm/capabilities?*',r=>r.fulfill({json:{version:'20.0 fixture',intake_staging:false,modules:{},models:{}}}));
  await page.route('**/smartco/pos/rm/catalog?*',r=>r.fulfill({json:{products:batch([{id:1,name:'Plat test'}]),categories:batch([]),tables:batch([])}}));
  await page.route('**/smartco/pos/csrf',r=>r.fulfill({json:{token:'test'}}));
  await page.route('**/smartco/pos/rm/creative/campaign',r=>{const p=new URLSearchParams(r.request().postData()??'');expect(p.get('config_id')).toBe('2');expect(p.get('product_ids')).toBe('1');return r.fulfill({json:{schema:'smartco.restaurant.creative.campaign.v2',brand:'Restaurant test',headline:'Découvrez notre sélection',body:'Plat test',format:'A4',products:[{id:1,name:'Plat test'}],image_brief:{instruction:'Visuel approuvé'},publication:{state:'draft',approved:false,automatic:false,checklist:['Revue humaine']},printable_html:'<!doctype html><p>Brouillon</p>'}})});
  await page.goto('/');await page.getByRole('button',{name:'Restaurant Management',exact:true}).click();const section=page.getByTestId('rm-creative');await section.getByRole('button',{name:'Charger le catalogue créatif'}).click();await section.getByLabel('Plat test').check();await section.getByRole('button',{name:'Préparer le brief'}).click();await expect(section.getByTestId('creative-preview')).toBeVisible();await expect(section.getByRole('button',{name:'Exporter le support HTML imprimable'})).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width+1);
 });
}
