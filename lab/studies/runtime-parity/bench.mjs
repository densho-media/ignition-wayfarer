// Runtime parity study (#115): one cold run of one engine along the shared visitor route, the same protocol for the Godot Web walk and
// the three.js parity slice. Lab code: nothing in the build reads it.
//
//   node lab/studies/runtime-parity/bench.mjs --base http://127.0.0.1:8765 --entry ignition-wayfarer/play/walk-<hash>.html
//        --engine godot|three [--profile phone|desktop] [--cpu 4] --out <dir> --tag <name>
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const BASE = arg('base'), ENTRY = arg('entry'), ENGINE = arg('engine'), PROFILE = arg('profile', 'phone');
const CPU = Number(arg('cpu', 1)), OUT = arg('out'), TAG = arg('tag', `${ENGINE}-${PROFILE}`);
const PREROLL_S = Number(arg('preroll', 14));
const ROUTE = { approach_s: 7, open_wait_s: 2.5, through_s: 8 };
const STICK = { x: 110, y: 300, push_px: 64 };
const DOOR_PLANE_Z_M = 2.82;
fs.mkdirSync(OUT, { recursive: true });

const PROFILES = {
  phone: { viewport: { width: 844, height: 390 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, isMobile: false, hasTouch: true },
};

function procMemory(profileDir) {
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

const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), `wf-parity-${TAG}-`));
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
  try { const s = await req.sizes(); requests.push({ url: req.url().replace(BASE, ''), body: s.responseBodySize, at_s: (Date.now() - t0) / 1000 }); } catch { }
});
const consoleLines = [];
page.on('console', (m) => consoleLines.push([Date.now(), m.text()]));
page.on('pageerror', (e) => consoleLines.push([Date.now(), 'pageerror ' + e.message]));

const godot = ENGINE === 'godot';
const rec = { tag: TAG, engine: ENGINE, profile: PROFILE, cpu_throttle: CPU, route: ROUTE, preroll_s: PREROLL_S, date: new Date().toISOString(), class: 'SW+EMU' };
const t0 = Date.now();
const url = godot ? `${BASE}/${ENTRY}?arg=--&arg=--touch-probe` : `${BASE}/slice/index.html`;
rec.url = url.replace(BASE, '');
await page.goto(url, { waitUntil: 'commit' });

const until = async (fn, ms) => { const end = Date.now() + ms; while (Date.now() < end) { const v = await page.evaluate(fn).catch(() => null); if (v) return v; await page.waitForTimeout(250); } return null; };
const touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts });
const tap = async (x, y) => { await touch('touchStart', [{ x, y, id: 7 }]); await page.waitForTimeout(200); await touch('touchEnd', []); };
const state = () => page.evaluate((g) => g
  ? { walk: window.wayfarerWalk || null, buttons: (window.wayfarerTouch || {}).buttons || [], scale: (window.wayfarerTouch || {}).scale_3d }
  : { walk: window.__slice.walk, buttons: window.__slice.buttons || [], scale: window.__slice.scale, doors: window.__slice.doors, info: window.__slice.info }, godot);
const track = [];
const sample = async (phase) => { const s = await state(); track.push({ t_s: +((Date.now() - t0) / 1000).toFixed(2), phase, walk: s.walk && { x: s.walk.x, y: s.walk.y, z: s.walk.z, speed: s.walk.speed, clip: s.walk.clip }, scale: s.scale }); return s; };
const holdStick = async (seconds, phase) => {
  await touch('touchStart', [{ x: STICK.x, y: STICK.y, id: 1 }]);
  const end = Date.now() + seconds * 1000;
  let k = 0;
  while (Date.now() < end) {
    await touch('touchMove', [{ x: STICK.x, y: STICK.y - STICK.push_px, id: 1 }]);
    if (++k % 4 === 0) await sample(phase);
    await page.waitForTimeout(250);
  }
  await touch('touchEnd', []);
};
const shot = (name) => page.screenshot({ path: path.join(OUT, `${TAG}_${name}.png`) });

try {
  if (godot) {
    const s = await until(() => { const t = window.wayfarerTouch; return t && t.panel && t.panel.length ? t : null; }, 900000);
    rec.control_s = (Date.now() - t0) / 1000;
    for (let k = 0; k < 4; k++) {
      const st = await page.evaluate(() => window.wayfarerTouch || {});
      const r = (st.panel || []).find(([t]) => String(t).startsWith('Start with tips'));
      if (!r) break;
      const [x, y, w, h] = r[1];
      await page.waitForTimeout(1000);
      await tap(x + w / 2, y + h / 2);
      await page.waitForTimeout(1500);
    }
    rec.welcome_closed_s = (Date.now() - t0) / 1000;
    rec.first_state = !!s;
  } else {
    const s = await until(() => window.__slice && (window.__slice.ready || window.__slice.error) ? window.__slice : null, 900000);
    rec.control_s = (Date.now() - t0) / 1000;
    rec.slice = s && { load_ms: s.load_ms, ready_ms: s.ready_ms, error: s.error, missing_leaves: s.missing_leaves };
  }
  rec.bytes_before_control = requests.filter((r) => r.at_s <= rec.control_s + 0.5).reduce((a, r) => a + r.body, 0);
  await page.waitForTimeout(PREROLL_S * 1000);
  await sample('spawn');
  await shot('1_spawn');

  await page.evaluate(() => { window.__rafLog = []; });
  const phases = {};
  const cut = async (name) => { const f = await page.evaluate(() => { const v = window.__rafLog.slice(); window.__rafLog = []; return v; }); phases[name] = f; };
  const scaleAtStart = (await state()).scale;
  await holdStick(ROUTE.approach_s, 'approach');
  await page.waitForTimeout(800);
  const atDoor = await sample('at_door');
  await cut('approach');
  await shot('2_door');
  const use = (atDoor.buttons || []).find(([id]) => id === 'exc.use');
  rec.use_label = use ? use[1] : null;
  if (use) { const [x, y, w, h] = use[2]; await tap(x + w / 2, y + h / 2); }
  rec.use_tapped = !!use;
  await page.waitForTimeout(ROUTE.open_wait_s * 1000);
  await sample('opened');
  await cut('door');
  await holdStick(ROUTE.through_s, 'through');
  await page.waitForTimeout(800);
  const end = await sample('through');
  await cut('through');
  await shot('3_through');
  rec.scale = { start: scaleAtStart, end: end.scale };
  rec.frames = Object.fromEntries(Object.entries(phases).map(([k, v]) => [k, stats(v)]));
  rec.frames.route = stats(Object.values(phases).flat());
  rec.stopped_at_door_z_m = atDoor.walk ? atDoor.walk.z : null;
  rec.through_door = !!(end.walk && end.walk.z > DOOR_PLANE_Z_M + 0.5);
  rec.end_walk = end.walk;
  rec.runtime_info = godot ? null : end.info;
  rec.track = track;
  const m = (await cdp.send('Performance.getMetrics')).metrics;
  rec.js_heap_used = m.find((x) => x.name === 'JSHeapUsedSize')?.value;
  rec.pss_bytes = procMemory(profileDir);
  rec.pss_total = Object.values(rec.pss_bytes).reduce((a, b) => a + b, 0);
  rec.webgl = await page.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); if (!g) return null; const d = g.getExtension('WEBGL_debug_renderer_info'); return d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER); });
} catch (e) {
  rec.error = String((e && e.stack) || e);
}
rec.requests = requests.map(({ url, body }) => ({ url, body }));
rec.bytes_total = requests.reduce((a, r) => a + r.body, 0);
const readyLine = consoleLines.find(([, t]) => /^WF_[A-Z_]+ ready/.test(t));
rec.ready_line_s = readyLine ? (readyLine[0] - t0) / 1000 : null;
rec.errors = consoleLines.filter(([, t]) => /error|pageerror/i.test(t) && !/GL Driver Message/.test(t)).slice(0, 8).map(([, t]) => t.slice(0, 200));
rec.wall_s = (Date.now() - t0) / 1000;
fs.writeFileSync(path.join(OUT, `${TAG}.json`), JSON.stringify(rec, null, 1));
console.log(JSON.stringify({ tag: TAG, control_s: rec.control_s, route: rec.frames && rec.frames.route, door_z: rec.stopped_at_door_z_m, through: rec.through_door, scale: rec.scale, pss: rec.pss_total, error: rec.error }));
await ctx.close();
fs.rmSync(profileDir, { recursive: true, force: true });
