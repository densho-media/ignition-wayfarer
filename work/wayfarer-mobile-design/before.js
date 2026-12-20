const { chromium } = require('playwright');
const path = require('path');

const site = process.argv[2] || 'http://localhost:8811/';
const pages = [['overview', ''], ['explore', 'explore/'], ['simulation', 'engineering/dust/'], ['engineering', 'engineering/'], ['status', 'status/']];

(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
  for (const [name, route] of pages) {
    const page = await context.newPage();
    await page.goto(site + route, { waitUntil: 'load' });
    await page.waitForTimeout(2500);
    await page.screenshot({ type: 'jpeg', quality: 84, timeout: 20000, path: path.join(__dirname, 'figures', `before-${name}.jpg`) });
    await page.close();
  }
  await browser.close();
})();
