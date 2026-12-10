import {test,expect} from '@playwright/test';
const formats=[[1024,768],[768,1024],[1366,1024],[800,1280],[390,844],[360,800],[1440,900]];
const batch=(rows:object[])=>({rows,truncated:false});
// Synthetic HTTP contract fixture, never a claim of actual Odoo integration.
const snapshot={changed:true,cursor:'fixture',company_id:1,config_id:1,
 tables:batch([{id:1,name:'Table 1',seats:4,floor_id:[1,'Salle']}]),
 orders:batch([{id:2,name:'POS/001',state:'draft',amount_total:24.5,amount_paid:0,table_id:[1,'Table 1']}]),
 sessions:batch([]),kds:batch([{id:3,station:'Cuisine',line_id:[1,'Plat'],state:'queued',create_date:'2026-12-08',write_date:'2026-12-08'}])};
for(const [width,height] of formats) for(const screen of ['Plan de salle','Caisse','Cuisine','Encaissement','Sessions','Qualification GO']) test(`${screen} ${width}x${height}`,async({page})=>{
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
 await page.setViewportSize({width,height});
 await page.route('**/smartco/pos/ux45/configs',r=>r.fulfill({json:{rows:[{id:1,name:'Fixture Odoo'}],truncated:false}}));
 await page.route('**/smartco/pos/ux45/feed?*',r=>r.fulfill({json:snapshot}));
 await page.route('**/smartco/pos/go/qualification',r=>r.fulfill({json:{version:'20.0 fixture',modules:{point_of_sale:'installed'},native_handoff_staging:false,fiscal_approved:false}}));
 await page.goto('/');const nav=page.getByRole('button',{name:screen,exact:true});await nav.click();
 if(screen!=='Qualification GO'){
  await expect(page.getByText('Dernière lecture Odoo', {exact:false})).toBeVisible();
  await expect(page.getByText('POS/001',{exact:true})).toBeVisible();
 }else{
  await expect(page.getByRole('heading',{name:'Qualification GO06–GO12'})).toBeVisible();
  await page.getByRole('button',{name:'Auditer les modules Odoo'}).click();
  await expect(page.getByText('point_of_sale',{exact:true})).toBeVisible();
 }
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBeTruthy();
 expect((await nav.boundingBox())!.height).toBeGreaterThanOrEqual(44);
 expect(errors).toEqual([]);
});
