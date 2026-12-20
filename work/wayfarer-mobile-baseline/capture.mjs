import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const HERE = path.dirname(fileURLToPath(import.meta.url));
const LAYOUT_PROBE = fs.readFileSync(path.join(HERE, 'layout.js'), 'utf8');

const USAGE = `node capture.mjs --base <site root URL, served like Pages by lab/studies/device-diagnostics/serve.py> --site <site dir> --out <dir>
  [--pages <page or folder prefix,...>] [--profiles phone-portrait,phone-landscape,desktop] [--shots phone-portrait,phone-landscape]`;
const arg = (name, fallback) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : fallback; };
const BASE = arg('base');
const SITE = arg('site');
const OUT = arg('out');
if (!BASE || !SITE || !OUT) { console.error(USAGE); process.exit(2); }
const ONLY = arg('pages', '').split(',').filter(Boolean);
const SHOTS = arg('shots', '').split(',').filter(Boolean);

const PROFILES = {
  'phone-portrait': { viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true },
  'phone-landscape': { viewport: { width: 844, height: 390 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1366, height: 768 }, deviceScaleFactor: 1, isMobile: false, hasTouch: false },
};
const CHOSEN = arg('profiles', Object.keys(PROFILES).join(',')).split(',');
const HEAVY = [/\.glb$/, /\.wasm$/, /\.pck$/, /\.bin$/, /engine-[^/]*\.js$/, /\/vendor\/three\//, /meshopt/, /draco/i];
const SETTLE_MS = 2000;

function pagesOf(dir, rel = '') {
  const out = [];
  for (const entry of fs.readdirSync(path.join(dir, rel), { withFileTypes: true })) {
    const sub = path.posix.join(rel, entry.name);
    if (entry.isDirectory() && !['vendor', 'model', 'thumbs'].includes(entry.name)) out.push(...pagesOf(dir, sub));
    else if (entry.name === 'index.html') out.push(sub);
  }
  return out.sort();
}

const pages = pagesOf(SITE).filter((p) => !ONLY.length || ONLY.some((s) => p === s || p.startsWith(s)));
fs.mkdirSync(path.join(OUT, 'shots'), { recursive: true });
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const records = {};
for (const profile of CHOSEN) {
  const context = await browser.newContext({ ...PROFILES[profile], serviceWorkers: 'block' });
  for (const rel of pages) {
    const page = await context.newPage();
    const cdp = await context.newCDPSession(page);
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
    const transfers = new Map();
    const failed = [];
    cdp.on('Network.responseReceived', (e) => transfers.set(e.requestId, { url: e.response.url, status: e.response.status, wire: 0 }));
    cdp.on('Network.loadingFinished', (e) => { const t = transfers.get(e.requestId); if (t) t.wire = e.encodedDataLength; });
    cdp.on('Network.loadingFailed', (e) => failed.push(e.errorText));
    const errors = [];
    page.on('pageerror', (e) => errors.push(String(e).slice(0, 200)));
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
    const url = BASE + rel.replace(/index\.html$/, '');
    const t0 = Date.now();
    let navigation = 'ok';
    try { await page.goto(url, { waitUntil: 'load', timeout: 45000 }); } catch (e) { navigation = String(e).slice(0, 120); }
    const loadMs = Date.now() - t0;
    await page.waitForTimeout(SETTLE_MS);
    let layout;
    try { layout = await page.evaluate(LAYOUT_PROBE); } catch (e) { layout = { error: String(e).slice(0, 200) }; }
    const files = [...transfers.values()].filter((t) => t.url.startsWith(BASE));
    const local = files.map((t) => ({ path: t.url.slice(BASE.length).split(/[?#]/)[0] || 'index.html', status: t.status, wire: t.wire }));
    const wire = local.reduce((s, t) => s + t.wire, 0);
    const byType = {};
    for (const t of local) { const ext = (t.path.match(/\.(\w+)$/) || [, 'html'])[1]; byType[ext] = (byType[ext] || 0) + t.wire; }
    if (SHOTS.includes(profile)) {
      const name = rel === 'index.html' ? 'overview' : rel.replace(/\/index\.html$/, '').replaceAll('/', '_');
      await page.screenshot({ path: path.join(OUT, 'shots', `${profile}--${name}.png`), timeout: 30000 }).catch(() => {});
    }
    records[rel] ??= {};
    records[rel][profile] = {
      navigation, load_ms: loadMs, requests: local.length, wire_bytes: wire, wire_by_type: byType,
      not_found: local.filter((t) => t.status >= 400).map((t) => t.path), failed: failed.slice(0, 8),
      heavy_without_click: local.filter((t) => HEAVY.some((h) => h.test(t.path))).map((t) => t.path),
      errors: errors.slice(0, 6), ...layout,
    };
    const r = records[rel][profile];
    console.log(`${profile.padEnd(16)} ${rel.padEnd(52)} ${(wire / 1024).toFixed(1).padStart(7)} kB ${String(r.requests).padStart(3)} req `
      + `${r.overflow_x ? 'OVERFLOW ' : ''}${r.heavy_without_click.length ? 'HEAVY ' : ''}${r.errors.length ? 'ERR' : ''}`);
    await page.close();
  }
  await context.close();
}
const browserVersion = browser.version();
await browser.close();
fs.writeFileSync(path.join(OUT, 'pages.json'), JSON.stringify({
  evidence_class: 'EMU', base: BASE, settle_ms: SETTLE_MS, browser: browserVersion,
  profiles: Object.fromEntries(CHOSEN.map((k) => [k, PROFILES[k]])), pages: records,
}, null, 1) + '\n');
console.log(`${pages.length} pages x ${CHOSEN.length} profiles -> ${path.join(OUT, 'pages.json')}`);
