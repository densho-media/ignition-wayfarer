// #116: one visitor path on the emulated phone, cold and then repeated in the same browser profile, against any built site (the
// production play build or the split prototype staged by split.py). Lab code: nothing in the build reads it.
// Evidence: EMU (Chromium phone emulation, 844 x 390 CSS px, DPR 3, touch) and SW (SwiftShader) for every time; bytes are counted on
// the wire of the local server (encodedDataLength, uncompressed); memory is the PSS of the run's Chromium processes.
//
//   node path_bench.mjs --base http://127.0.0.1:8766/ignition-wayfarer/ --path interior|exterior|drone --out <dir> --tag <name>
//        [--between '<shell command run between the cold and the repeat visit, e.g. publishing a code fix>']
//
// interior: open the walk (#interior) to its touch control; exterior: open EVA Operations (#exterior) to its touch control;
// drone: open the walk, tap Outside, take the drone and release it (the WF-7 inspection's first steps). Each path is run cold, then
// the page is left and the same path is run again (repeat: what the browser cache keeps).
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execSync } from 'node:child_process';
const { chromium } = createRequire(import.meta.url)('playwright');

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const BASE = arg('base'), OUT = arg('out'), TAG = arg('tag', 'path'), PATH = arg('path', 'interior'), BETWEEN = arg('between');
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
  let total = 0, renderer = 0;
  for (const pid of ours) {
    try {
      const v = Number((fs.readFileSync(`/proc/${pid}/smaps_rollup`, 'utf8').match(/^Pss:\s+(\d+)/m) || [, 0])[1]) * 1024;
      total += v;
      if (procs[pid].cmd.includes('--type=renderer')) renderer += v;
    } catch { }
  }
  return { total_mb: +(total / 1e6).toFixed(0), renderer_mb: +(renderer / 1e6).toFixed(0) };
}

const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), `wf-path-${TAG}-`));
const ctx = await chromium.launchPersistentContext(profileDir, {
  viewport: { width: 844, height: 390 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true,
  args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const page = ctx.pages()[0] || await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
await cdp.send('Network.enable');
let wire = 0, cached = 0;
const urls = {};
const reqUrl = {};
cdp.on('Network.requestWillBeSent', (e) => { reqUrl[e.requestId] = e.request.url; });
cdp.on('Network.loadingFinished', (e) => {
  wire += e.encodedDataLength;
  const name = (reqUrl[e.requestId] || '').split('/').pop().split('?')[0];
  if (e.encodedDataLength > 0) urls[name] = (urls[name] || 0) + e.encodedDataLength;
});
cdp.on('Network.requestServedFromCache', () => { cached++; });
const lines = [];
page.on('console', (m) => lines.push([Date.now(), m.text()]));
const sleep = (ms) => page.waitForTimeout(ms);
const until = async (fn, ms, a) => { const end = Date.now() + ms; while (Date.now() < end) { const v = await page.evaluate(fn, a).catch(() => null); if (v) return v; await sleep(200); } return null; };
const tap = async (x, y) => { await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y, id: 7 }] }); await sleep(150); await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); };
const lineAfter = async (prefix, t0, ms) => { const end = Date.now() + ms; while (Date.now() < end) { const l = lines.find(([t, s]) => t >= t0 && s.startsWith(prefix)); if (l) return (l[0] - t0) / 1000; await sleep(200); } return null; };
const tapButton = async (id, ms = 60000) => {
  const b = await until((id) => (window.wayfarerTouch?.buttons || []).find((b) => b[0] === id) || null, ms, id);
  if (!b) throw new Error(`no touch button ${id}`);
  await tap(b[2][0] + b[2][2] / 2, b[2][1] + b[2][3] / 2);
};
const packLines = (t0) => lines.filter(([t, s]) => t >= t0 && s.startsWith('WF_PACKS')).map(([t, s]) => ({ at_s: (t - t0) / 1000, ...JSON.parse(s.replace(/^WF_PACKS (boot )?/, '')) }));

async function welcome() {
  for (let k = 0; k < 4; k++) {
    const st = await page.evaluate(() => window.wayfarerTouch || {});
    const r = (st.panel || []).find(([t]) => String(t).startsWith('Start with tips'));
    if (!r) break;
    await sleep(800);
    await tap(r[1][0] + r[1][2] / 2, r[1][1] + r[1][3] / 2);
    await sleep(2500);
  }
}

async function visit(label) {
  const w0 = wire, c0 = cached, t0 = Date.now();
  for (const k in urls) delete urls[k];
  const entry = await page.evaluate(() => fetch('play/play.json', { cache: 'no-store' }).then((r) => r.json()).then((p) => p.entry));
  const hash = PATH === 'exterior' ? '#exterior' : '#interior';
  await page.goto(new URL(`play/${entry}?arg=--&arg=--touch-probe${hash}`, page.url()).href, { waitUntil: 'commit' });
  const readyLine = PATH === 'exterior' ? 'WF_EVA_OPS ready' : 'WF_EXCURSION ready';
  const rec = { visit: label, entry };
  rec.engine_s = await until(() => window.wayfarerPlay?.state === 'running' ? true : null, 900000).then(() => (Date.now() - t0) / 1000);
  rec.ready_s = await lineAfter(readyLine, t0, 900000);
  rec.control_s = await until(() => window.wayfarerTouch && window.wayfarerTouch.scene ? true : null, 300000).then((v) => v ? (Date.now() - t0) / 1000 : null);
  rec.wire_to_control_mb = +((wire - w0) / 1e6).toFixed(2);
  rec.files_to_control = Object.fromEntries(Object.entries(urls).filter(([, v]) => v > 50000).map(([k, v]) => [k, +(v / 1e6).toFixed(2)]));
  rec.served_from_cache = cached - c0;
  await welcome();
  await sleep(3000);
  rec.memory_at_control = pss(profileDir);
  if (PATH === 'drone') {
    let t1 = Date.now();
    const w1 = wire;
    await tapButton('exc.eva');
    rec.outside_s = await lineAfter('WF_EVA_OPS ready', t1, 600000);
    rec.outside_wire_mb = +((wire - w1) / 1e6).toFixed(2);
    rec.outside_control_s = await until(() => window.wayfarerEva && window.wayfarerTouch?.scene ? true : null, 120000).then((v) => v ? (Date.now() - t1) / 1000 : null);
    await welcome();
    t1 = Date.now();
    await tapButton('evaops.drone');
    rec.drone_control_s = await until(() => window.wayfarerEva?.active === 'drone' ? true : null, 60000).then((v) => v ? (Date.now() - t1) / 1000 : null);
    t1 = Date.now();
    await tapButton('evaops.dock');
    rec.drone_released_s = await until(() => window.wayfarerEva && window.wayfarerEva.docked === false ? true : null, 60000).then((v) => v ? (Date.now() - t1) / 1000 : null);
    await sleep(3000);
    rec.memory_drone = pss(profileDir);
  }
  rec.packs = packLines(t0);
  rec.session = await page.evaluate(() => window.wayfarerSession ? { loads: window.wayfarerSession.loads, switches: window.wayfarerSession.switches, place: window.wayfarerSession.place } : null).catch(() => null);
  rec.wire_total_mb = +((wire - w0) / 1e6).toFixed(2);
  await page.screenshot({ path: path.join(OUT, `${TAG}_${label}.png`) });
  return rec;
}

const rec = { tag: TAG, path: PATH, date: new Date().toISOString(), class: 'EMU+SW', profile: 'phone 844x390 DPR 3, touch', base: BASE };
try {
  await page.goto(BASE, { waitUntil: 'load' });
  rec.cold = await visit('cold');
  await page.goto(BASE, { waitUntil: 'load' });
  await sleep(3000);
  rec.after_leave = pss(profileDir);
  if (BETWEEN) { execSync(BETWEEN); rec.between = BETWEEN; await sleep(1000); }
  rec.repeat = await visit('repeat');
} catch (e) {
  rec.error = String(e && e.stack || e);
}
rec.console_errors = lines.filter(([, t]) => t.startsWith('ERROR') || t.includes('SCRIPT ERROR') || t.includes('failed')).map(([, t]) => t.slice(0, 200)).slice(0, 10);
fs.writeFileSync(path.join(OUT, `${TAG}.json`), JSON.stringify(rec, null, 1));
console.log(JSON.stringify(rec).slice(0, 2500));
await ctx.close();
fs.rmSync(profileDir, { recursive: true, force: true });
