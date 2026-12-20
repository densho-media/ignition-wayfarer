// Screenshots and image transfers of demo.html per viewport: node work/wayfarer-discover-media/shots.js (from the repository root).
const { chromium, devices } = require('playwright');
const http = require('http');
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '../..');
const SHOTS = path.join(__dirname, 'shots');
const VIEWPORTS = [
  { name: 'phone-portrait', width: 390, height: 844, scale: 3, mobile: true },
  { name: 'phone-landscape', width: 844, height: 390, scale: 3, mobile: true },
  { name: 'tablet-portrait', width: 768, height: 1024, scale: 2, mobile: true },
  { name: 'desktop', width: 1440, height: 900, scale: 1, mobile: false },
];
const TYPES = { '.html': 'text/html', '.webp': 'image/webp', '.js': 'text/javascript', '.css': 'text/css' };

const server = http.createServer((req, res) => {
  const file = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!file.startsWith(ROOT) || !fs.existsSync(file)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' });
  fs.createReadStream(file).pipe(res);
});

(async () => {
  await new Promise(r => server.listen(0, r));
  const base = `http://127.0.0.1:${server.address().port}/work/wayfarer-discover-media/demo.html`;
  fs.mkdirSync(SHOTS, { recursive: true });
  const browser = await chromium.launch();
  const report = {};
  for (const v of VIEWPORTS) {
    const context = await browser.newContext({ viewport: { width: v.width, height: v.height }, deviceScaleFactor: v.scale,
      isMobile: v.mobile, hasTouch: v.mobile });
    const page = await context.newPage();
    const images = [];
    page.on('response', async r => {
      if (!r.url().endsWith('.webp')) return;
      const body = await r.body().catch(() => Buffer.alloc(0));
      images.push({ file: r.url().replace(/^.*?\/(web|work)\//, '$1/'), bytes: body.length });
    });
    await page.goto(base, { waitUntil: 'networkidle' });
    const firstView = images.map(i => ({ ...i }));
    await page.screenshot({ path: path.join(SHOTS, `${v.name}-first-view.jpg`), type: 'jpeg', quality: 80, scale: 'css' });
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(800);
    await page.screenshot({ path: path.join(SHOTS, `${v.name}-full.jpg`), type: 'jpeg', quality: 80, scale: 'css', fullPage: true });
    const sum = list => list.reduce((a, i) => a + i.bytes, 0);
    report[v.name] = { viewport: `${v.width}x${v.height}@${v.scale}x`, first_view: firstView, first_view_bytes: sum(firstView),
      after_scroll: images, after_scroll_bytes: sum(images) };
    await context.close();
  }
  await browser.close();
  server.close();
  fs.writeFileSync(path.join(__dirname, 'transfers.json'), JSON.stringify(report, null, 1) + '\n');
  for (const [k, r] of Object.entries(report)) console.log(k, r.viewport, 'first view', r.first_view_bytes, 'B, after scroll', r.after_scroll_bytes, 'B');
})();
