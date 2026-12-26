// Shared: open one built site's game page in an emulated phone (EMU+SW) with the probes, drive it by touch.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import zlib from 'node:zlib';
const { chromium } = createRequire(import.meta.url)('playwright');
export const option = (name, otherwise) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : otherwise; };
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.wasm': 'application/wasm', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png' };
export const sleep = ms => new Promise(go => setTimeout(go, ms));
export function serve(site, gate = () => null) {
  const sent = [];
  const server = http.createServer((ask, answer) => {
    let name = decodeURIComponent(ask.url.split(/[?#]/)[0]).replace(/^\/ignition-wayfarer/, '');
    if (name.endsWith('/')) name += 'index.html';
    const file = path.join(site, name), refuse = gate(name);
    if (refuse === 'cut') return answer.destroy();
    if (!fs.existsSync(file) || fs.statSync(file).isDirectory()) { sent.push([name, 404]); return answer.writeHead(404).end(); }
    sent.push([name, fs.statSync(file).size]);
    answer.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream', 'content-length': fs.statSync(file).size, 'cache-control': 'max-age=600' });
    fs.createReadStream(file).pipe(answer);
  }).listen(0);
  return { server, sent, base: `http://127.0.0.1:${server.address().port}/ignition-wayfarer/` };
}
export const READY = { interior: 'WF_EXCURSION ready', exterior: 'WF_EVA_OPS ready', helm: 'WF_HELM ready' };
export async function open({ site, shape = 'landscape', reduced = false, sound = false, args = [], start = 'interior', ledger = true, gate, channel }) {
  const here = path.dirname(new URL(import.meta.url).pathname);
  const web = serve(site, gate);
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', ...(sound ? ['--autoplay-policy=no-user-gesture-required'] : [])] });
  const viewport = shape === 'portrait' ? { width: 390, height: 844 } : { width: 844, height: 390 };
  const context = await browser.newContext({ viewport, deviceScaleFactor: 2, hasTouch: true, isMobile: true, reducedMotion: reduced ? 'reduce' : 'no-preference' });
  if (ledger) await context.addInitScript({ path: path.join(here, 'ledger.js') });
  await context.addInitScript({ path: path.join(here, '../../../web/play/phone-probe.js') });
  const page = await context.newPage(), devtools = await context.newCDPSession(page);
  page.setDefaultTimeout(120000);
  const ask = (f, given) => page.evaluate(f, given), refused = [];
  page.on('requestfailed', r => refused.push([r.url().split('/').pop(), r.failure()?.errorText]));
  page.on('pageerror', e => refused.push(['pageerror', String(e).slice(0, 300)]));
  async function until(f, given, seconds, what) {
    for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(25)) { const got = await ask(f, given); if (got) return got; }
    throw new Error('waited in vain for ' + what);
  }
  const now = () => ask(() => performance.now());
  const button = id => ask(i => window.wfProbe.button(i), id);
  const press = async (id, seconds = 40) => { const b = await until(i => window.wfProbe.button(i), id, seconds, 'the button ' + id); await ask(r => { window.wfProbe.tap(r); }, b); return b; };
  async function welcomed() {
    for (let i = 0; i < 4; i++) {
      const s = await ask(() => window.wfProbe.panel('Start'));
      if (!s) return;
      await sleep(400);
      await ask(b => { window.wfProbe.tap(b); }, s);
      await sleep(1200);
    }
  }
  const mb = v => v == null ? null : +(v / 1e6).toFixed(1);
  async function memory() {
    await devtools.send('HeapProfiler.collectGarbage');
    const js = await devtools.send('Runtime.getHeapUsage');
    const own = await ask(() => window.wfMemory ? { game: window.wfMemory.heap()?.inUse, capacity: window.wfMemory.wasm?.buffer.byteLength, graphics: window.wfMemory.ledger().total, peak: window.wfMemory.ledger().peak } : {});
    return { game: mb(own.game), capacity: mb(own.capacity), graphics: mb(own.graphics), graphics_peak: mb(own.peak), js: mb(js.usedSize), page_buffers: mb(js.backingStorageSize ?? 0) };
  }
  const release = JSON.parse(fs.readFileSync(path.join(site, 'release.json')));
  async function go(at = start, extra = '') {
    const all = ['--', '--touch-probe', '--probe', ...(args.some(a => a.startsWith('--graphics')) ? [] : ['--graphics=low']), ...args];
    await page.goto(web.base + release.experiences.play.page + '?' + all.map(a => 'arg=' + a).join('&') + extra + '#' + at, { waitUntil: 'commit' });
    const kind = /helm/.test(at) ? 'helm' : /exterior/.test(at) ? 'exterior' : 'interior';
    const ready = await until(r => window.wfProbe?.said(r), READY[kind], 120, at);
    await until(() => window.wayfarerTouch && (window.wayfarerTouch.buttons.length || window.wayfarerTouch.panel.length), null, 60, 'the buttons');
    await ask(() => { window.wfProbe.drag(innerWidth * 0.6, innerHeight * 0.32, 60, 0, 200); });
    const control = await until(r => window.wfProbe.answered.find(a => a[0] > r)?.[1], ready, 60, 'a first touch');
    return { ready: Math.round(ready), control: Math.round(control), programs: await ask(() => window.wfProbe.programs) };
  }
  async function change(id, to, limit = 120) {
    const b = await until(i => window.wfProbe.button(i), id, 60, 'the way to ' + to);
    const programs = await ask(() => window.wfProbe.programs), pressed = await now();
    await ask(r => { window.wfProbe.tap(r); }, b);
    const opened = await until(([r, p]) => window.wfProbe.said(r, p), [READY[to], pressed], limit, to);
    await ask(() => { window.wfProbe.drag(innerWidth * 0.6, innerHeight * 0.32, 60, 0, 200); });
    const handled = await until(r => window.wfProbe.answered.find(a => a[0] > r)?.[1], opened, 60, 'a touch in ' + to);
    await sleep(1500);
    const s = await ask(([a, z]) => window.wfProbe.spread(a, z), [pressed, await now()]);
    await welcomed();
    return { to, ready: Math.round(opened - pressed), handled: Math.round(handled - pressed), longest_gap: s.gap.longest, longest_step: s.step.longest, programs: await ask(() => window.wfProbe.programs) - programs };
  }
  const watch = async seconds => { const from = await now(); await sleep(seconds * 1000); return ask(f => window.wfProbe.spread(f), from); };
  const shot = async file => { try { await page.screenshot({ path: file, timeout: 120000 }); } catch (e) { refused.push(['screenshot', String(e).slice(0, 80)]); } };
  const errors = () => ask(() => window.wfProbe.errors.slice(0, 20)).catch(() => []);
  const close = async () => { await browser.close(); web.server.close(); };
  return { page, context, browser, devtools, ask, until, now, button, press, welcomed, memory, go, change, watch, shot, errors, close, refused, sent: web.sent, base: web.base, release, viewport };
}
