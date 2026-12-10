import {test,expect} from '@playwright/test';
for(const [width,height] of [[1440,900],[1024,768],[390,844]]){
 test(`restaurant layout ${width}`,async({page},testInfo)=>{
  await page.setViewportSize({width,height});await page.goto('/');
  // Use the application's explicit demo mode before exercising the UI.
  await page.getByRole('button',{name:/démo/i}).first().click();
  await page.getByRole('button',{name:'Plan de salle',exact:true}).first().click();
  await expect(page.locator('.t41-floor')).toBeVisible();
  await page.screenshot({path:testInfo.outputPath(`floor-${width}.png`),fullPage:true});
  await page.locator('.t41-floor button').first().click();
  await page.locator('.t41-products button').first().click();
  await expect(page.locator('.t41-line')).toHaveCount(1);
  await page.screenshot({path:testInfo.outputPath(`pos-${width}.png`),fullPage:true});
 });
}
