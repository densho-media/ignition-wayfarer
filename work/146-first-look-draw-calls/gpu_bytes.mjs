// Vertex and index buffer bytes the first look uploads at its default view (what three.js keeps on the GPU), for a built site.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { createReadStream, existsSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const site = resolve(process.argv[2]);
const server = createServer((q, r) => {
  let f = join(site, decodeURIComponent(q.url.split(/[?#]/)[0]).replace('/ignition-wayfarer/', ''));
  if (existsSync(f) && statSync(f).isDirectory()) f = join(f, 'index.html');
  if (!existsSync(f)) { r.writeHead(404).end(); return; }
  r.writeHead(200, { 'Content-Type': f.endsWith('.js') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : 'application/octet-stream' });
  createReadStream(f).pipe(r);
}).listen(0, '127.0.0.1');
await new Promise((ok) => server.once('listening', ok));
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage();
await page.goto(`http://127.0.0.1:${server.address().port}/ignition-wayfarer/explore/`);
await page.waitForFunction('window.wayfarerExplore && window.wayfarerExplore.ready', null, { timeout: 240000 });
const bytes = await page.evaluate(() => {
  const seen = new Set();
  let total = 0;
  const add = (a) => {
    if (!a) return;
    const key = a.isInterleavedBufferAttribute ? a.data : a;
    if (seen.has(key)) return;
    seen.add(key);
    const byteSize = a.isInterleavedBufferAttribute ? a.data.array.byteLength : a.array ? a.array.byteLength : a.count * a.itemSize * (a.normalized && a.itemSize === 3 ? 1 : 4);
    total += byteSize;
  };
  window.wayfarerExplore.model.traverse((o) => {
    if (!o.isMesh || !o.visible || !o.geometry.attributes.position) return;
    for (const a of Object.values(o.geometry.attributes)) add(a);
    add(o.geometry.index);
  });
  return Math.round(total / 1e5) / 10;
});
console.log(JSON.stringify({ site: process.argv[2], drawn_buffer_mb: bytes }));
await browser.close();
server.close();
