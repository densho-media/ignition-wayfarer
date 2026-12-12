// Mobile runtime study (#85): one cold run of one runtime and view in Chromium (Playwright), the same protocol for the Godot Web walk
// and the browser-native prototype. Lab code: nothing in the build reads it.
//
//   node lab/studies/mobile-runtime/bench.mjs --base http://127.0.0.1:8765 --entry ignition-wayfarer/play/walk-<hash>.html
//        --runtime godot|proto --view interior|exterior --profile phone|desktop [--cpu 4] --seconds 20 --out <dir> --tag <name>
//
// Measures: transferred bytes by kind (local server, uncompressed), time to first control (the walk's touch welcome or EVA ready line;
// the prototype's ready flag), frame intervals by requestAnimationFrame over a fixed window while the stick is held forward (interior)
// or a slow orbit drag runs (exterior), renderer counters where the runtime exposes them, JS heap, and the resident memory of every
// Chromium process of the run by type. Evidence class: SW (SwiftShader) for frame times; bytes and counters are renderer independent.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');   // CommonJS resolution honours NODE_PATH

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const BASE = arg('base'), ENTRY = arg('entry'), RUNTIME = arg('runtime'), VIEW = arg('view'), PROFILE = arg('profile', 'phone');
const SECONDS = Number(arg('seconds', 20)), CPU = Number(arg('cpu', 1)), OUT = arg('out'), TAG = arg('tag', `${RUNTIME}-${VIEW}-${PROFILE}`);
const ASSET = arg('asset', 'assets/docked-meshopt.glb');
fs.mkdirSync(OUT, { recursive: true });

const PROFILES = {
  phone: { viewport: { width: 844, height: 390 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, isMobile: false, hasTouch: false },
};

function procMemory(profileDir) {
  // the browser process (its command line names the profile) and every descendant, proportional set size by process type
  const procs = {};
  for (const pid of fs.readdirSync('/proc').filter((d) => /^\d+$/.test(d))) {
    try {
      const cmd = fs.readFileSync(`/proc/${pid}/cmdline`, 'utf8');
      const ppid = fs.readFileSync(`/proc/${pid}/stat`, 'utf8').split(') ')[1].split(' ')[1];
      procs[pid] = { cmd, ppid };
    } catch { }
  }
  const ours = new Set(Object.keys(procs).filter((p) => procs[p].cmd.includes(profileDir) && !procs[p].cmd.includes('--type=')));
  let grew = true;
  while (grew) { grew = false; for (const p in procs) if (!ours.has(p) && ours.has(procs[p].ppid)) { ours.add(p); grew = true; } }
  const out = {};
  for (const pid of ours) {
    const type = (procs[pid].cmd.match(/--type=([a-z-]+)/) || [, 'browser'])[1];
    try {
      const st = fs.readFileSync(`/proc/${pid}/smaps_rollup`, 'utf8');
      out[type] = (out[type] || 0) + Number((st.match(/^Pss:\s+(\d+)/m) || [, 0])[1]) * 1024;
    } catch { }
  }
  return out;
}

const stats = (xs) => {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b), p = (f) => s[Math.min(s.length - 1, Math.floor(f * s.length))];
  const mean = s.reduce((a, b) => a + b, 0) / s.length;
  return { n: s.length, p50_ms: +p(0.5).toFixed(1), p95_ms: +p(0.95).toFixed(1), max_ms: +s[s.length - 1].toFixed(1), fps_mean: +(1000 / mean).toFixed(2) };
};

const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), `wf-bench-${TAG}-`));
const ctx = await chromium.launchPersistentContext(profileDir, {
  ...PROFILES[PROFILE], args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info'],
});
const page = ctx.pages()[0] || await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
await cdp.send('Performance.enable');
if (CPU > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: CPU });
await page.addInitScript(() => {
  window.__rafLog = [];
  let last = 0;
  const tick = (t) => { if (last) window.__rafLog.push(t - last); last = t; requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
});
const requests = [];
page.on('requestfinished', async (req) => {
  try { const s = await req.sizes(); requests.push({ url: req.url().replace(BASE, ''), bytes: s.responseBodySize + s.responseHeadersSize, body: s.responseBodySize }); } catch { }
});
const consoleLines = [];
page.on('console', (m) => consoleLines.push([Date.now(), m.text()]));

const rec = { tag: TAG, runtime: RUNTIME, view: VIEW, profile: PROFILE, cpu_throttle: CPU, seconds: SECONDS, date: new Date().toISOString(), class: 'SW' };
const t0 = Date.now();
let url;
if (RUNTIME === 'godot') url = `${BASE}/${ENTRY}?arg=--&arg=--touch-probe${VIEW === 'exterior' ? '#exterior' : ''}`;
else url = `${BASE}/proto/index.html?mode=${VIEW}&asset=${encodeURIComponent(ASSET)}`;
rec.url = url.replace(BASE, '');
await page.goto(url, { waitUntil: 'commit' });

const until = async (fn, ms) => { const end = Date.now() + ms; while (Date.now() < end) { const v = await page.evaluate(fn).catch(() => null); if (v) return v; await page.waitForTimeout(250); } return null; };
const touchEv = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts });
const W = PROFILES[PROFILE].viewport.width, H = PROFILES[PROFILE].viewport.height;

try {
  if (RUNTIME === 'godot' && VIEW === 'interior') {
    const s = await until(() => { const t = window.wayfarerTouch; return t && t.panel && t.panel.length ? t : (window.wayfarerTouch && window.wayfarerTouch.mode === '' && window.wayfarerTouch.scene ? window.wayfarerTouch : null); }, 900000);
    rec.control_s = (Date.now() - t0) / 1000;
    rec.control_state = s ? { mode: s.mode, scale_3d: s.scale_3d } : null;
    // tap through the touch welcome as web_check does (Start with tips)
    for (let k = 0; k < 4; k++) {
      const st = await page.evaluate(() => window.wayfarerTouch || {});
      const r = (st.panel || []).find(([t]) => String(t).startsWith('Start with tips'));
      if (!r) break;
      const [x, y, w, h] = r[1];
      await page.waitForTimeout(1000);
      if (PROFILE === 'phone') { await touchEv('touchStart', [{ x: x + w / 2, y: y + h / 2, id: 7 }]); await page.waitForTimeout(300); await touchEv('touchEnd', []); }
      else await page.mouse.click(x + w / 2, y + h / 2);
      await page.waitForTimeout(3000);
    }
    rec.after_welcome_s = (Date.now() - t0) / 1000;
  } else if (RUNTIME === 'godot') {
    const ok = await until(() => true, 1000);
    const end = Date.now() + 900000;
    while (Date.now() < end && !consoleLines.some(([, t]) => t.startsWith('WF_EVA_OPS ready'))) await page.waitForTimeout(250);
    rec.control_s = (Date.now() - t0) / 1000;
    // CTRL-001: a new browser profile opens the controls setup first (desktop keys); answer it with the player's own keys, as
    // web_check does, and record how long the visitor spends there before the drone can move
    const keys = ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space', 'Shift', 'Comma', 'Period', 'Digit9', 'KeyQ', 'KeyE', 'KeyR'];
    let answered = 0;
    for (const k of keys) {
      const st = await page.evaluate(() => window.wayfarerControls ? { state: window.wayfarerControls.state, mode: window.wayfarerControls.mode, asking: window.wayfarerControls.asking } : null);
      if (!st || st.state === '') break;
      await page.keyboard.press(k === 'Space' ? ' ' : k, { delay: 150 });
      answered++;
      await page.waitForTimeout(1200);
    }
    rec.setup_answers = answered;
    rec.setup_done_s = (Date.now() - t0) / 1000;
    rec.setup_state = await page.evaluate(() => window.wayfarerControls ? { state: window.wayfarerControls.state, missing: window.wayfarerControls.missing } : null);
  } else {
    const s = await until(() => window.__proto && (window.__proto.ready || window.__proto.error) ? window.__proto : null, 900000);
    rec.control_s = (Date.now() - t0) / 1000;
    rec.proto = s && { load_ms: s.load_ms, ready_ms: s.ready_ms, error: s.error, gpu: s.gpu, webgpu: s.webgpu };
  }
  await page.waitForTimeout(6000);                  // the protocol's Godot warm-up (WEB_GRAPHICS 9.2), used for both runtimes
  await page.screenshot({ path: path.join(OUT, `${TAG}_start.png`) });
  // the measured window: interior holds the stick forward (left thumb), exterior drags a slow orbit (right side)
  await page.evaluate(() => { window.__rafLog = []; });
  const where = () => page.evaluate(() => window.__proto ? { s: window.__proto.s } : (window.wayfarerTouch ? JSON.stringify(window.wayfarerTouch.scene || {}).slice(0, 400) : null));
  const before = await where();
  const sx = VIEW === 'interior' ? 110 : W * 0.7, sy = VIEW === 'interior' ? H - 90 : H * 0.5;
  if (PROFILE === 'phone') await touchEv('touchStart', [{ x: sx, y: sy, id: 1 }]);
  else { await page.mouse.move(sx, sy); await page.mouse.down(); }
  const tEnd = Date.now() + SECONDS * 1000;
  let k = 0;
  while (Date.now() < tEnd) {
    const nx = VIEW === 'interior' ? sx : sx + 60 * Math.sin(k / 6), ny = VIEW === 'interior' ? sy - 64 : sy;
    if (PROFILE === 'phone') await touchEv('touchMove', [{ x: nx, y: ny, id: 1 }]);
    else await page.mouse.move(nx, ny);
    k++;
    await page.waitForTimeout(250);
  }
  if (PROFILE === 'phone') await touchEv('touchEnd', []);
  else await page.mouse.up();
  const frames = await page.evaluate(() => window.__rafLog.slice());
  rec.frames = stats(frames);
  rec.moved = { before, after: await where() };
  rec.runtime_state = await page.evaluate(() => window.__proto ? { info: window.__proto.info, scale: window.__proto.scale, fps: window.__proto.fps, gpu: window.__proto.gpu, webgpu: window.__proto.webgpu }
    : (window.wayfarerTouch ? { scale_3d: window.wayfarerTouch.scale_3d, fps: window.wayfarerTouch.fps, mode: window.wayfarerTouch.mode } : null));
  rec.webgl = await page.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); if (!g) return null; const d = g.getExtension('WEBGL_debug_renderer_info'); return d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER); });
  rec.webgpu_adapter = await page.evaluate(async () => { if (!navigator.gpu) return 'navigator.gpu absent'; try { const a = await navigator.gpu.requestAdapter(); return a ? (a.info ? `${a.info.vendor} ${a.info.architecture} ${a.info.description}`.trim() || 'adapter' : 'adapter') : 'no adapter'; } catch (e) { return 'error ' + e.message; } });
  await page.screenshot({ path: path.join(OUT, `${TAG}_end.png`) });
  const m = (await cdp.send('Performance.getMetrics')).metrics;
  rec.js_heap_used = m.find((x) => x.name === 'JSHeapUsedSize')?.value;
  rec.pss_bytes = procMemory(profileDir);
  rec.pss_total = Object.values(rec.pss_bytes).reduce((a, b) => a + b, 0);
} catch (e) {
  rec.error = String(e && e.stack || e);
}
rec.requests = requests.length;
const kinds = {};
for (const r of requests) { const k = (r.url.match(/\.([a-z0-9]+)(?:[?#]|$)/i) || [, 'other'])[1]; kinds[k] = (kinds[k] || 0) + r.body; }
rec.bytes_by_kind = kinds;
rec.bytes_total = requests.reduce((a, r) => a + r.body, 0);
const readyLine = consoleLines.find(([, t]) => /^WF_[A-Z_]+ ready/.test(t));
rec.ready_line_s = readyLine ? (readyLine[0] - t0) / 1000 : null;
rec.console_tail = consoleLines.slice(-6).map(([, t]) => t.slice(0, 200));
rec.wall_s = (Date.now() - t0) / 1000;
fs.writeFileSync(path.join(OUT, `${TAG}.json`), JSON.stringify(rec, null, 1));
console.log(JSON.stringify({ tag: TAG, control_s: rec.control_s, frames: rec.frames, bytes: rec.bytes_total, pss: rec.pss_total, error: rec.error }));
await ctx.close();
fs.rmSync(profileDir, { recursive: true, force: true });
