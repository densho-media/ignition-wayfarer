// WF-9 (#93): sustained helm performance on an emulated phone. Opens the play build at the helm (#helm), runs the mission clock at
// 10,000x and samples the helm's own frame counter, the flight's step cost and lag, and the browser's memory every 10 s for --minutes;
// then leaves for the walk (Inside), comes back (Helm) and records the switch times and the flight's continuity.
// Lab code: nothing in the build reads it. Evidence class: EMU (Chromium phone emulation) and SW (SwiftShader) for every time and
// frame rate, so the numbers are relative only; memory is the PSS of the run's Chromium processes.
//
//   node lab/studies/flight-state/helm_bench.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --out <dir> [--minutes 10]
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const BASE = arg('base'), OUT = arg('out'), MINUTES = Number(arg('minutes', 10));
fs.mkdirSync(OUT, { recursive: true });

function pss(profileDir) {
  const procs = {};
  for (const pid of fs.readdirSync('/proc').filter((d) => /^\d+$/.test(d))) {
    try {
      procs[pid] = { cmd: fs.readFileSync(`/proc/${pid}/cmdline`, 'utf8'), ppid: fs.readFileSync(`/proc/${pid}/stat`, 'utf8').split(') ')[1].split(' ')[1] };
    } catch { }
  }
  const ours = new Set(Object.keys(procs).filter((p) => procs[p].cmd.includes(profileDir) && !procs[p].cmd.includes('--type=')));
  let grew = true;
  while (grew) { grew = false; for (const p in procs) if (!ours.has(p) && ours.has(procs[p].ppid)) { ours.add(p); grew = true; } }
  let total = 0;
  for (const pid of ours) {
    try { total += Number((fs.readFileSync(`/proc/${pid}/smaps_rollup`, 'utf8').match(/^Pss:\s+(\d+)/m) || [, 0])[1]) * 1024; } catch { }
  }
  return +(total / 1e6).toFixed(0);
}

const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-helm-bench-'));
const ctx = await chromium.launchPersistentContext(profileDir, {
  viewport: { width: 844, height: 390 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true,
  args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const page = ctx.pages()[0] || await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
const lines = [];
page.on('console', (m) => lines.push([Date.now(), m.text()]));
const sleep = (ms) => page.waitForTimeout(ms);
const until = async (fn, ms, a) => { const end = Date.now() + ms; while (Date.now() < end) { const v = await page.evaluate(fn, a).catch(() => null); if (v) return v; await sleep(250); } return null; };
const tap = async (x, y) => { await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y, id: 7 }] }); await sleep(150); await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); };
const btn = (id) => until((id) => (window.wayfarerTouch?.buttons || []).find((b) => b[0] === id) || null, 120000, id);
const press = async (id) => { const b = await btn(id); if (!b) throw new Error('no button ' + id); await tap(b[2][0] + b[2][2] / 2, b[2][1] + b[2][3] / 2); };
const probe = () => page.evaluate(() => ({ scene: window.wayfarerTouch?.scene || null, flight: window.wayfarerSession?.flight || null }));

const rec = { date: new Date().toISOString(), class: 'EMU+SW', profile: 'phone 844x390 DPR 3, touch', minutes: MINUTES, samples: [] };
try {
  await page.goto(BASE, { waitUntil: 'load' });
  const entry = await page.evaluate(() => fetch('play/play.json', { cache: 'no-store' }).then((r) => r.json()).then((p) => p.entry));
  const t0 = Date.now();
  await page.goto(new URL(`play/${entry}?arg=--&arg=--touch-probe#helm`, page.url()).href, { waitUntil: 'commit' });
  await until(() => window.wayfarerTouch?.scene?.scene === 'helm', 900000);
  rec.helm_ready_s = (Date.now() - t0) / 1000;
  for (let k = 0; k < 4; k++) {                     // the first-visit touch welcome, as session_bench.mjs taps it through
    const st = await page.evaluate(() => window.wayfarerTouch || {});
    const r = (st.panel || []).find(([t]) => String(t).startsWith('Start with tips'));
    if (!r) break;
    await sleep(800);
    await tap(r[1][0] + r[1][2] / 2, r[1][1] + r[1][3] / 2);
    await sleep(2500);
  }
  for (let i = 0; i < 4; i++) { await press('helm.warp_up'); await sleep(600); }
  await sleep(5000);
  const end = Date.now() + MINUTES * 60000;
  while (Date.now() < end) {
    await sleep(10000);
    const p = await probe();
    rec.samples.push({ t_s: Math.round((Date.now() - t0) / 1000), fps: p.scene?.fps, warp: p.flight?.warp, phase: p.flight?.phase,
      met_s: p.flight?.met_s, step_us: p.flight?.step_us, lag_ticks: p.flight?.lag_ticks, pss_mb: pss(profileDir) });
  }
  const left = (await probe()).flight;
  let t = Date.now();
  await press('helm.inside');
  await until(() => window.wayfarerTouch?.scene?.scene === 'excursion' && (window.wayfarerTouch.buttons || []).some((b) => b[0] === 'exc.helm'), 600000);
  rec.to_walk_s = (Date.now() - t) / 1000;
  await sleep(20000);
  t = Date.now();
  await press('exc.helm');
  await until(() => window.wayfarerTouch?.scene?.scene === 'helm', 600000);
  rec.to_helm_s = (Date.now() - t) / 1000;
  const back = (await probe()).flight;
  rec.continuity = { left_met_s: left?.met_s, back_met_s: back?.met_s, left_steps: left?.steps, back_steps: back?.steps, back_phase: back?.phase };
  await page.screenshot({ path: path.join(OUT, 'helm_bench_end.png') });
  const f = rec.samples.map((s) => s.fps).filter((v) => typeof v === 'number').sort((a, b) => a - b);
  rec.fps = f.length ? { min: f[0], median: f[Math.floor(f.length / 2)], max: f[f.length - 1] } : null;
  rec.pss_mb = { first: rec.samples[0]?.pss_mb, last: rec.samples.at(-1)?.pss_mb };
} catch (e) {
  rec.error = String(e && e.stack || e);
}
rec.console_errors = lines.filter(([, t]) => t.startsWith('ERROR') || t.includes('SCRIPT ERROR')).map(([, t]) => t.slice(0, 200)).slice(0, 10);
fs.writeFileSync(path.join(OUT, 'helm_bench.json'), JSON.stringify(rec, null, 1));
console.log(JSON.stringify(rec).slice(0, 3000));
await ctx.close();
fs.rmSync(profileDir, { recursive: true, force: true });
