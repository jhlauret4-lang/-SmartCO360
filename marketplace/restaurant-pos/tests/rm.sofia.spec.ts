import {test,expect} from '@playwright/test';
const sizes=[[1024,768],[768,1024],[1366,1024],[800,1280],[390,844],[360,800],[1440,900]];
for(const [width,height] of sizes)test(`Sofia ${width}x${height}`,async({page})=>{
 await page.setViewportSize({width,height});
 const errors:string[]=[];page.on('pageerror',e=>errors.push(String(e)));
 await page.route('**/smartco/pos/ux45/configs',r=>r.fulfill({json:{rows:[{id:7,name:'Restaurant test'}],truncated:false}}));
 await page.route('**/smartco/pos/rm/sofia/snapshot?*',r=>{const a=new URL(r.request().url()).searchParams.get('agent');return r.fulfill({json:{agent:a,config_id:7,company_id:1,title:'Sofia',destination:'Restaurant Management',start:'2026-12-01T00:00:00Z',stop:'2026-12-08T00:00:00Z',generated_at:'2026-12-08T12:00:00Z',metrics:[{key:'orders',label:'Commandes de test',value:42,unit:''}],details:[],recommendations:[{title:'Revue humaine',explanation:'Vérifier Odoo',evidence:['orders'],severity:'info',requires_human:true}],limitations:['Données simulées'],llm_enabled:false,execution_enabled:false}})});
 await page.goto('/');await page.getByRole('button',{name:'Sofia',exact:true}).click();await page.getByRole('button',{name:'Analyser les données Odoo'}).click();await expect(page.getByText('Commandes de test',{exact:true})).toBeVisible();await expect(page.getByText('Revue humaine')).toBeVisible();await expect(page.getByText('Connecteur IA désactivé.',{exact:false})).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2)).toBeTruthy();expect(errors).toEqual([]);
 await page.getByRole('button',{name:'Food Cost & Menu Engineering',exact:false}).click();await expect(page.getByText('Commandes de test',{exact:true})).toHaveCount(0);
});
