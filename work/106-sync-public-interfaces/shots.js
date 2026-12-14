// Homepage and viewer screenshots of a built site served under /ignition-wayfarer/ (before/after review for #106).
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const [site, out, mode] = process.argv.slice(2);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp',
  '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml', '.wasm': 'application/wasm', '.glsl': 'text/plain' };
const server = http.createServer((q, r) => {
  let u = decodeURIComponent(q.url.split('?')[0].split('#')[0]).replace(/^\/ignition-wayfarer/, '');
  let f = path.join(site, u); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0);
(async () => {
  const base = `http://127.0.0.1:${server.address().port}/ignition-wayfarer/`;
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  fs.mkdirSync(out, { recursive: true });
  const home = async (name, opts) => {
    const p = await browser.newPage(opts); await p.goto(base, { waitUntil: 'networkidle' }); await p.waitForTimeout(800);
    await p.screenshot({ path: `${out}/${name}.png` }); await p.close();
  };
  await home('home-desktop', { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  await home('home-phone', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  if (mode === 'viewer') {
    const cams = { 'cam-forward': '64.69,-155.21,134.03,67.65,19.59,-11.89', 'cam-rings': '299.21,-19.67,150.34,80.1,19.36,-14.65', 'cam-stern': '-382.67,2.37,101.54,-21.51,1.26,2.06' };
    for (const [name, cam] of Object.entries(cams)) {
      const p = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
      await p.goto(`${base}viewer/#cam=${cam}`); await p.waitForFunction(() => window.wayfarer && window.wayfarer.model, null, { timeout: 240000 });
      await p.waitForTimeout(4000); await p.screenshot({ path: `${out}/${name}.png` }); await p.close();
    }
  }
  await browser.close(); server.close();
})().catch(e => { console.error(e); process.exit(1); });
