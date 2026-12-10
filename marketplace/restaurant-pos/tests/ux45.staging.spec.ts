import {test,expect} from '@playwright/test';
// Read-only by default. Explicit opt-in before changing a staging KDS record.
const url=process.env.UX45_STAGING_URL, config=process.env.UX45_CONFIG_ID, auth=process.env.UX45_STORAGE_STATE;
test('two tablets and KDS: scoped feed, outage, optional transition',async({browser})=>{
 test.skip(!url||!config||!auth||process.env.UX45_STAGING_CONFIRMED!=='YES','Requires authorized staging and authenticated storage state');
 const contexts=await Promise.all([0,1,2].map(()=>browser.newContext({storageState:auth,viewport:{width:1024,height:768},serviceWorkers:'block'})));
 try{
 const pages=await Promise.all(contexts.map(c=>c.newPage()));
 for(const [i,p] of pages.entries()){
  await p.goto(url!);await p.getByRole('button',{name:i===2?'Cuisine':'Serveur',exact:true}).click();
  await p.getByTestId('config45').selectOption(config!);
  await expect(p.getByRole('status')).toContainText('Dernière lecture Odoo');
  await expect(p.getByText('Pilote · paiements SmartCo désactivés')).toBeVisible();
 }
 if(process.env.UX45_MUTATE_KDS==='YES'){
  const target=process.env.UX45_PREP_LABEL; if(!target)throw Error('Explicit test preparation label required');
  const card=pages[2].locator('article').filter({hasText:target});await expect(card).toHaveCount(1);
  const before=await card.innerText();await card.getByRole('button',{name:'Étape suivante'}).click();
  for(const p of pages)await expect.poll(async()=>await p.locator('article').filter({hasText:target}).allTextContents(),{timeout:15000}).not.toEqual([before]);
 }
 await pages[0].route('**/smartco/pos/ux45/feed?*',r=>r.abort());
 await expect(pages[0].getByRole('status')).toContainText('Indisponible');
 await expect(pages[0].getByRole('heading',{name:'Commandes de la configuration'})).toHaveCount(0);
 await pages[0].unroute('**/smartco/pos/ux45/feed?*');
 await expect(pages[0].getByRole('status')).toContainText('Dernière lecture Odoo',{timeout:15000});
 }finally{await Promise.all(contexts.map(c=>c.close()));}
});
