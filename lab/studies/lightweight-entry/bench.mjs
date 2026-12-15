// Lightweight first view (#128): one Chromium session per profile against a site served like Pages (device-diagnostics/serve.py).
// Lab code: nothing in the build, CI or the site reads it.
//
//   node lab/studies/lightweight-entry/bench.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --profile phone|desktop --out <dir>
//        [--seconds 12] [--cpu 1] [--handoff interior|none] [--page entry|viewer] [--tag <name>]
//
// --page viewer runs the same cold and repeat protocol on the existing Explore Ship viewer, as the baseline the preview is held against.
//
// Runs, in one browser profile: cold (cache cleared), repeat (navigate away, then back; the HTTP cache keeps max-age=600), and, when
// asked, the handoff: from the preview, tap Walk inside, press Start on the existing launch page and wait for the Godot walk to give
// control (device-diagnostics probe.js milestones), answering a first visit's welcome (touch) or controls setup (keys) as drive.mjs does. Wire bytes come from the DevTools network log (encodedDataLength, headers
// included); a request under play/ (the Godot engine, the shared walk and EVA pack, play.json) or any .pck before the visitor's tap fails the opt-in check.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const HERE = path.dirname(fileURLToPath(import.meta.url));
const PROBE_SRC = fs.readFileSync(path.join(HERE, '../device-diagnostics/probe.js'), 'utf8');
const arg = (name, fallback) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : fallback; };
const BASE = arg('base'), OUT = arg('out'), PROFILE = arg('profile', 'phone');
const SECONDS = Number(arg('seconds', 12)), CPU_THROTTLE = Number(arg('cpu', 1)), HANDOFF = arg('handoff', 'none');
const PAGE = arg('page', 'entry');
const TAG = arg('tag', `${PAGE}_${PROFILE}${CPU_THROTTLE > 1 ? `_cpu${CPU_THROTTLE}` : ''}`);
const ENTRY = new URL('lab-entry/', BASE).href;
const PAGES = {
  entry: { url: ENTRY, ready: () => window.__entry && (window.__entry.ready_ms !== null || window.__entry.error) ? { ready_ms: window.__entry.ready_ms, error: window.__entry.error, ship: window.__entry.ship, renderer: window.__entry.renderer } : null,
           reset: () => { window.__entry.frame_ms.length = 0; window.__entry.draws = 0; },
           motion: () => ({ frame_ms: window.__entry.frame_ms.slice(), draws: window.__entry.draws, camera: window.__entry.camera() }),
           draws: () => window.__entry.draws },
  viewer: { url: new URL('viewer/', BASE).href, ready: () => window.wayfarer?.stats?.ready_ms != null ? { ready_ms: Math.round(window.wayfarer.stats.ready_ms), renderer: { calls: window.wayfarer.stats.calls, triangles: window.wayfarer.stats.triangles } } : null,
            reset: () => { window.__viewerFrames = []; window.__viewerRenders0 = window.wayfarer.stats.renders; const s = window.wayfarer.stats; const push = s.frame_ms.push.bind(s.frame_ms); s.frame_ms.push = (v) => { window.__viewerFrames.push(v); return push(v); }; },
            motion: () => ({ frame_ms: window.__viewerFrames.slice(), draws: window.wayfarer.stats.renders - window.__viewerRenders0, camera: [...window.wayfarer.camera.position.toArray(), ...window.wayfarer.controls.target.toArray()] }),
            draws: () => window.wayfarer.stats.renders },
};
const SPEC = PAGES[PAGE];
const GODOT_OR_EVA = /\/play\/|\.pck(\?|$)|godot/i;
const PROFILES = {
  phone: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  'phone-landscape': { viewport: { width: 844, height: 390 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, isMobile: false, hasTouch: false },
};
const touchProfile = PROFILES[PROFILE].hasTouch;
const SETUP_KEYS = ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', ' ', 'Shift', 'Comma', 'Period', 'Digit9', 'KeyQ', 'KeyE', 'KeyR', 'KeyF', 'KeyC'];
fs.mkdirSync(OUT, { recursive: true });

function chromiumPss(profileDir) {
  const procs = {};
  for (const pid of fs.readdirSync('/proc').filter((d) => /^\d+$/.test(d))) {
    try { procs[pid] = { cmd: fs.readFileSync(`/proc/${pid}/cmdline`, 'utf8'), ppid: fs.readFileSync(`/proc/${pid}/stat`, 'utf8').split(') ')[1].split(' ')[1] }; } catch { }
  }
  const ours = new Set(Object.keys(procs).filter((p) => procs[p].cmd.includes(profileDir) && !procs[p].cmd.includes('--type=')));
  for (let grew = true; grew;) { grew = false; for (const p in procs) if (!ours.has(p) && ours.has(procs[p].ppid)) { ours.add(p); grew = true; } }
  const pss = {};
  for (const pid of ours) {
    const type = (procs[pid].cmd.match(/--type=([a-z-]+)/) || [, 'browser'])[1];
    try { pss[type] = (pss[type] || 0) + Number((fs.readFileSync(`/proc/${pid}/smaps_rollup`, 'utf8').match(/^Pss:\s+(\d+)/m) || [, 0])[1]) * 1024; } catch { }
  }
  return { by_type: pss, total: Object.values(pss).reduce((a, b) => a + b, 0) };
}

const percentiles = (xs) => {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b), at = (f) => s[Math.min(s.length - 1, Math.floor(f * s.length))];
  return { n: s.length, p50_ms: +at(0.5).toFixed(1), p95_ms: +at(0.95).toFixed(1), max_ms: +s[s.length - 1].toFixed(1) };
};

const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), `wf-entry-${TAG}-`));
const context = await chromium.launchPersistentContext(profileDir, {
  ...PROFILES[PROFILE], args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info'],
});
await context.addInitScript({ content: `${PROBE_SRC};if (location.pathname.includes('/play/')) wfDiag.install(window, 'interior');` });
const page = context.pages()[0] || await context.newPage();
const cdp = await context.newCDPSession(page);
await cdp.send('Network.enable');
await cdp.send('Performance.enable');
if (CPU_THROTTLE > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: CPU_THROTTLE });

let netLog = [];
const pending = new Map();
cdp.on('Network.responseReceived', (e) => pending.set(e.requestId, { url: e.response.url, cached: !!(e.response.fromDiskCache || e.response.fromMemoryCache), status: e.response.status, encoding: e.response.headers['content-encoding'] || e.response.headers['Content-Encoding'] || '' }));
cdp.on('Network.requestServedFromCache', (e) => { const r = pending.get(e.requestId); if (r) r.cached = true; });
cdp.on('Network.loadingFinished', (e) => { const r = pending.get(e.requestId); if (r) netLog.push({ ...r, wire: e.encodedDataLength, t: Date.now() }); });
const consoleErrors = [];
page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text().slice(0, 300)); });
page.on('pageerror', (e) => consoleErrors.push(String(e).slice(0, 300)));

const until = async (fn, timeoutMs) => {
  const end = Date.now() + timeoutMs;
  while (Date.now() < end) { const v = await fn().catch(() => null); if (v) return v; await page.waitForTimeout(200); }
  return null;
};
const touch = (type, touchPoints) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints });
const summarizeNet = (log) => {
  const rel = (u) => u.replace(new URL(BASE).origin, '');
  return { requests: log.length, wire_bytes: log.reduce((a, r) => a + r.wire, 0), from_cache: log.filter((r) => r.cached).length,
           files: log.map((r) => ({ url: rel(r.url), wire: r.wire, cached: r.cached, encoding: r.encoding })),
           godot_or_eva: log.filter((r) => GODOT_OR_EVA.test(rel(r.url))).map((r) => rel(r.url)) };
};

async function canvasBox() { return page.evaluate(() => { const r = document.getElementById('view').getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }); }

async function orbitAndZoom(seconds) {
  const b = await canvasBox();
  const cx = b.x + b.w / 2, cy = b.y + b.h / 2;
  await page.evaluate(SPEC.reset);
  const end = Date.now() + seconds * 1000 * 0.7;
  if (touchProfile) await touch('touchStart', [{ x: cx, y: cy, id: 1 }]); else { await page.mouse.move(cx, cy); await page.mouse.down(); }
  for (let k = 0; Date.now() < end; k++) {
    const x = cx + b.w * 0.25 * Math.sin(k / 8), y = cy + b.h * 0.05 * Math.cos(k / 11);
    if (touchProfile) await touch('touchMove', [{ x, y, id: 1 }]); else await page.mouse.move(x, y);
    await page.waitForTimeout(100);
  }
  if (touchProfile) await touch('touchEnd', []); else await page.mouse.up();
  const zoomEnd = Date.now() + seconds * 1000 * 0.3;
  for (let k = 0; Date.now() < zoomEnd; k++) {
    if (touchProfile) {
      const spread = 40 + (k % 20) * 6;
      if (k % 20 === 0) await touch('touchStart', [{ x: cx - 40, y: cy, id: 2 }, { x: cx + 40, y: cy, id: 3 }]);
      await touch('touchMove', [{ x: cx - spread, y: cy, id: 2 }, { x: cx + spread, y: cy, id: 3 }]);
      if (k % 20 === 19) await touch('touchEnd', []);
    } else {
      await page.mouse.move(cx, cy);
      await page.mouse.wheel(0, -120);
    }
    await page.waitForTimeout(100);
  }
  if (touchProfile) await touch('touchEnd', []);
  await page.waitForTimeout(1600);
  return page.evaluate(SPEC.motion);
}

async function previewRun(kind) {
  if (kind === 'cold') {
    await cdp.send('Network.clearBrowserCache');
    await cdp.send('Storage.clearDataForOrigin', { origin: new URL(BASE).origin, storageTypes: 'all' });
  }
  await page.goto('about:blank');
  netLog = [];
  const t0 = Date.now();
  await page.goto(SPEC.url, { waitUntil: 'commit' });
  const ready = await until(() => page.evaluate(SPEC.ready), 600000);
  const readyWallS = (Date.now() - t0) / 1000;
  const b = await canvasBox();
  if (touchProfile) { await touch('touchStart', [{ x: b.x + b.w / 2, y: b.y + b.h / 2, id: 9 }]); await touch('touchEnd', []); }
  else await page.mouse.click(b.x + b.w / 2, b.y + b.h / 2);
  const firstInteraction = PAGE === 'entry' ? await until(() => page.evaluate(() => window.__entry.first_interaction_ms), 10000) : null;
  const beforeInteraction = summarizeNet(netLog);
  await page.screenshot({ path: path.join(OUT, `${TAG}_${kind}_ready.png`) });
  await page.waitForTimeout(2500);
  const d0 = await page.evaluate(SPEC.draws);
  await page.waitForTimeout(5000);
  const idle = (await page.evaluate(SPEC.draws)) - d0;
  const motion = await orbitAndZoom(SECONDS);
  await page.screenshot({ path: path.join(OUT, `${TAG}_${kind}_after_orbit.png`) });
  const metrics = (await cdp.send('Performance.getMetrics')).metrics;
  return {
    kind, ready_wall_s: readyWallS, page_ready_ms: ready?.ready_ms, first_interaction_ms: firstInteraction, error: ready?.error,
    ship: ready?.ship, renderer: ready?.renderer, network_to_first_interaction: beforeInteraction,
    idle_draws_5s: idle, orbit: { draws: motion.draws, frames: percentiles(motion.frame_ms.slice(1)), camera_after: motion.camera },
    js_heap_used: metrics.find((m) => m.name === 'JSHeapUsedSize')?.value, pss: chromiumPss(profileDir),
    godot_or_eva_before_opt_in: summarizeNet(netLog).godot_or_eva,
  };
}

async function handoffRun() {
  await page.goto('about:blank');
  await page.goto(ENTRY, { waitUntil: 'load' });
  await until(() => page.evaluate(() => window.__entry?.ready_ms !== null), 600000);
  const pssPreview = chromiumPss(profileDir);
  netLog = [];
  const t0 = Date.now();
  await page.click('#walk');
  await page.waitForURL(/\/interior\//);
  await until(() => page.evaluate(() => !document.getElementById('start').disabled), 30000);
  const launchS = (Date.now() - t0) / 1000;
  await page.click('#start');
  const reached = await until(() => page.evaluate(() => window.__wfDiagState?.blockedBy || window.__wfDiagState?.milestonesMs.control != null || window.__wfDiagState?.milestonesMs.failed != null), 900000);
  const firstDialogS = (Date.now() - t0) / 1000;
  let answers = 0;
  for (let attempt = 0; attempt < SETUP_KEYS.length + 4; attempt++) {
    const s = await page.evaluate(() => ({ blocked: window.__wfDiagState?.blockedBy, control: window.__wfDiagState?.milestonesMs.control != null, panel: (window.wayfarerTouch && window.wayfarerTouch.panel) || [] })).catch(() => null);
    if (!s || s.control || !s.blocked) break;
    const welcome = s.panel.find(([text]) => String(text).startsWith('Start with tips'));
    if (welcome) {
      const [x, y, w, h] = welcome[1];
      if (touchProfile) { await touch('touchStart', [{ x: x + w / 2, y: y + h / 2, id: 7 }]); await page.waitForTimeout(250); await touch('touchEnd', []); }
      else await page.mouse.click(x + w / 2, y + h / 2);
    } else {
      await page.keyboard.press(SETUP_KEYS[answers % SETUP_KEYS.length], { delay: 150 });
    }
    answers++;
    await page.waitForTimeout(1200);
  }
  const control = await until(() => page.evaluate(() => window.__wfDiagState?.milestonesMs.control != null), 120000);
  const controlS = (Date.now() - t0) / 1000;
  await page.waitForTimeout(3000);
  await page.screenshot({ path: path.join(OUT, `${TAG}_handoff_control.png`) });
  const net = summarizeNet(netLog);
  const files = net.files;
  return { reached: !!reached, control: !!control, to_launch_page_s: launchS, tap_to_first_dialog_s: firstDialogS, dialog_answers: answers, tap_to_control_s: controlS, wire_bytes: net.wire_bytes, requests: net.requests,
           preview_files_refetched: files.filter((f) => f.url.includes('/lab-entry/')).length,
           largest: [...files].sort((a, b) => b.wire - a.wire).slice(0, 6), pss_preview: pssPreview, pss_at_control: chromiumPss(profileDir) };
}

const record = { tag: TAG, profile: PROFILE, viewport: PROFILES[PROFILE], cpu_throttle: CPU_THROTTLE, seconds: SECONDS, date: new Date().toISOString(),
                 class: 'EMU + SW (emulated viewport, SwiftShader in a 4-core cloud container); bytes and the opt-in check are renderer independent' };
try {
  record.webgl = await page.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); const d = g?.getExtension('WEBGL_debug_renderer_info'); return g ? (d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER)) : null; });
  record.cold = await previewRun('cold');
  record.repeat = await previewRun('repeat');
  if (HANDOFF === 'interior' && PAGE === 'entry') record.handoff = await handoffRun();
} catch (e) {
  record.error = String(e && e.stack || e);
}
record.console_errors = consoleErrors;
fs.writeFileSync(path.join(OUT, `${TAG}.json`), JSON.stringify(record, null, 1));
const brief = (r) => r && { ready_s: r.ready_wall_s, first_ms: r.first_interaction_ms, wire_mb: +(r.network_to_first_interaction.wire_bytes / 1e6).toFixed(3), p50: r.orbit.frames?.p50_ms, p95: r.orbit.frames?.p95_ms, godot: r.godot_or_eva_before_opt_in.length, pss_mb: Math.round(r.pss.total / 1e6) };
console.log(JSON.stringify({ tag: TAG, cold: brief(record.cold), repeat: brief(record.repeat), handoff: record.handoff && { s: record.handoff.tap_to_control_s, mb: +(record.handoff.wire_bytes / 1e6).toFixed(2), control: record.handoff.control }, error: record.error, console_errors: consoleErrors.length }));
await context.close();
fs.rmSync(profileDir, { recursive: true, force: true });
