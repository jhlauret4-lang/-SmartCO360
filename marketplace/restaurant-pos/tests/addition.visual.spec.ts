import { test, expect } from '@playwright/test';

const references = [
  [1, '.order-paper'], [2, '.table-grid'], [3, '.payment-wallet'],
  [4, '.phone-menu'], [5, '.reservation-form'], [6, '.report-stats'],
  [7, '.counter-desk'], [8, '.counter-focus'], [9, '.express-pay'],
  [19, '.order-paper'], [11, '.thermal'], [12, '.action-tray'], [13, '.thermal'],
] as const;

for (const [width, height] of [[1440, 900], [390, 844]]) {
  test(`13 références restaurant à ${width}px`, async ({ page }, testInfo) => {
    test.setTimeout(90_000);
    await page.setViewportSize({ width, height });
    await page.route('https://fonts.googleapis.com/**', route => route.abort());
    for (const [index, [route, selector]] of references.entries()) {
      // Keep the visual fixture independent of external font availability.
      await page.goto(`/addition.html#${route}`, { waitUntil: 'domcontentloaded' });
      await expect(page.locator(selector).first()).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      if (width === 1440)
        await page.screenshot({ path: testInfo.outputPath(`reference-${index + 1}.jpg`), quality: 85 });
    }
  });
}
