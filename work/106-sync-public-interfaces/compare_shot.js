// The Build sequence still (radiator blades step) for build_preview.jpg, from a built site.
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const [site, out] = process.argv.slice(2);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.jpg': 'image/jpeg' };
const server = http.createServer((q, r) => {
  let f = path.join(site, decodeURIComponent(q.url.split('?')[0]).replace(/^\/ignition-wayfarer/, ''));
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0);
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
  await p.goto(`http://127.0.0.1:${server.address().port}/ignition-wayfarer/engineering/compare/#P08`);
  await p.waitForFunction(() => window.compare, null, { timeout: 60000 }); await p.evaluate(() => window.compare.start());
  await p.waitForFunction(() => window.compare.ready, null, { timeout: 240000 }); await p.evaluate(() => window.compare.select('P08'));
  await p.waitForTimeout(5000);
  await p.locator('#stage').screenshot({ path: out });
  await browser.close(); server.close();
})().catch(e => { console.error(e); process.exit(1); });
