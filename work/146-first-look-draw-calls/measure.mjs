// First look (#146): draw calls, triangles, GPU buffers, ready time, frame cost and a canvas still per profile and pose, for a built site.
//   node measure.mjs <site dir> <out dir> [label]
// SwiftShader in this container: frame times are SW, relative only (docs/WEB_GRAPHICS.md section 10).
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import { createServer } from 'node:http';
import { createReadStream, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { extname, join, resolve } from 'node:path';

const [siteArg, outArg, label = 'run'] = process.argv.slice(2);
const site = resolve(siteArg);
const out = resolve(outArg);
mkdirSync(out, { recursive: true });
const BASE = '/ignition-wayfarer/';
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.png': 'image/png', '.glsl': 'text/plain', '.svg': 'image/svg+xml' };

const server = createServer((request, response) => {
  let path = decodeURIComponent(request.url.split(/[?#]/)[0]);
  if (!path.startsWith(BASE)) { response.writeHead(404).end(); return; }
  let file = join(site, path.slice(BASE.length));
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
  if (!existsSync(file)) { response.writeHead(404).end(); return; }
  response.writeHead(200, { 'Content-Type': TYPES[extname(file)] ?? 'application/octet-stream' });
  createReadStream(file).pipe(response);
}).listen(0, '127.0.0.1');
await new Promise((ok) => server.once('listening', ok));
const url = `http://127.0.0.1:${server.address().port}${BASE}explore/`;

const PROFILES = {
  phone: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  landscape: { viewport: { width: 844, height: 390 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, isMobile: false, hasTouch: false },
};
const POSES = {
  habitat: [64.69, -155.21, 134.03, 67.65, 19.59, -11.89],
  bow: [299.21, -19.67, 150.34, 80.1, 19.36, -14.65],
  aft: [-382.67, 2.37, 101.54, -21.51, 1.26, 2.06],
  brow_close: [205, 25, 60, 150, 0, 0],
};
const FRAMES = 40;

const counters = `(() => { const r = window.wayfarerExplore.renderer; return r; })()`;
const orbitFrames = `(async (frames) => {
  const canvas = document.getElementById('view');
  const times = [];
  for (let i = 0; i < frames; i++) {
    const before = window.wayfarerExplore.draws;
    const started = performance.now();
    canvas.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true }));
    while (window.wayfarerExplore.draws === before) await new Promise((r) => requestAnimationFrame(r));
    times.push(performance.now() - started);
  }
  times.sort((a, b) => a - b);
  const at = (q) => Math.round(times[Math.min(times.length - 1, Math.floor(q * times.length))]);
  return { p50_ms: at(0.5), p95_ms: at(0.95) };
})`;

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-precise-memory-info', '--js-flags=--expose-gc'] });
const results = { label, url: BASE + 'explore/', renderer: 'SwiftShader software WebGL (SW, relative only)', profiles: {} };
for (const [name, profile] of Object.entries(PROFILES)) {
  const context = await browser.newContext(profile);
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  const record = { poses: {} };
  for (const pose of ['default', ...Object.keys(POSES)]) {
    const hash = pose === 'default' ? '' : `#cam=${POSES[pose].join(',')}`;
    await page.goto('about:blank');
    await page.goto(url + hash);
    await page.waitForFunction('window.wayfarerExplore && (window.wayfarerExplore.ready || window.wayfarerExplore.error)', null, { timeout: 240000 });
    const state = await page.evaluate(`(() => { const e = window.wayfarerExplore; return { error: e.error, readyMs: e.readyMs, renderer: e.renderer,
      memory: e.memory, batches: e.batches?.length, batchMs: e.batchMs, heapMb: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) : null }; })()`);
    await page.waitForTimeout(2000);
    state.heapAfterGcMb = await page.evaluate('(() => { window.gc(); return Math.round(performance.memory.usedJSHeapSize / 1e6); })()');
    await page.locator('#view').screenshot({ path: join(out, `${name}_${pose}.png`) });
    const frames = pose === 'default' || pose === 'bow' ? await page.evaluate(`${orbitFrames}(${FRAMES})`) : null;
    record.poses[pose] = { ...state, frames };
    console.log(label, name, pose, JSON.stringify(record.poses[pose]));
  }
  record.errors = errors.slice(0, 5);
  results.profiles[name] = record;
  await context.close();
}
await browser.close();
server.close();
writeFileSync(join(out, 'measure.json'), JSON.stringify(results, null, 1) + '\n');
