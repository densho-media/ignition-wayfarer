// WF-5 (#89) follow-up of the mobile runtime study: one visitor session on an emulated phone, from the Overview to the walk, three
// perspective round trips (walk -> spacewalk -> walk), Exit back to the site, then a repeat visit in the same browser profile.
// Lab code: nothing in the build reads it. Evidence class: EMU (Chromium phone emulation) and SW (SwiftShader) for every time;
// bytes are counted on the wire of a local uncompressed server (encodedDataLength), memory is the PSS of the run's Chromium processes.
//
//   node lab/studies/mobile-runtime/session_bench.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --out <dir> --tag <name>
//        [--switch keys|touch] [--rounds 3]
// --switch keys sends the scenes' default keys (F9 out, F8 back), which both the session build and the earlier build understand;
// --switch touch taps the session build's Outside / Inside buttons.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const BASE = arg('base'), OUT = arg('out'), TAG = arg('tag', 'session'), SWITCH = arg('switch', 'keys'), ROUNDS = Number(arg('rounds', 3));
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

const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), `wf-session-${TAG}-`));
const ctx = await chromium.launchPersistentContext(profileDir, {
  viewport: { width: 844, height: 390 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true,
  args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const page = ctx.pages()[0] || await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
await cdp.send('Network.enable');
let wire = 0, cached = 0;
cdp.on('Network.loadingFinished', (e) => { wire += e.encodedDataLength; });
cdp.on('Network.requestServedFromCache', () => { cached++; });
const lines = [];
page.on('console', (m) => lines.push([Date.now(), m.text()]));
const sleep = (ms) => page.waitForTimeout(ms);
const until = async (fn, ms) => { const end = Date.now() + ms; while (Date.now() < end) { const v = await page.evaluate(fn).catch(() => null); if (v) return v; await sleep(250); } return null; };
const tap = async (x, y) => { await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y, id: 7 }] }); await sleep(150); await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); };
const tapSel = (sel) => page.tap(sel);   // page links and buttons: a real tap (touchstart, touchend, click)
const key = async (k) => { await page.keyboard.down(k); await sleep(120); await page.keyboard.up(k); };
const lineAfter = async (prefix, t0, ms) => { const end = Date.now() + ms; while (Date.now() < end) { const l = lines.find(([t, s]) => t >= t0 && s.startsWith(prefix)); if (l) return (l[0] - t0) / 1000; await sleep(200); } return null; };
const button = (id) => page.evaluate((id) => (window.wayfarerTouch?.buttons || []).find((b) => b[0] === id) || null, id);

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

async function board(label) {
  // the visitor's path: the launcher's Start (the Overview card leads there), the engine, the walk's ready line
  const w0 = wire, c0 = cached, t0 = Date.now();
  await until(() => document.getElementById('start') && !document.getElementById('start').disabled, 60000);
  // Start opens play.entry; the probe argument (as in bench.mjs and web_check) publishes the touch layer's buttons for the taps
  const entry = await page.evaluate(() => fetch('../play/play.json', { cache: 'no-store' }).then((r) => r.json()).then((p) => p.entry));
  await page.goto(new URL(`../play/${entry}?arg=--&arg=--touch-probe#interior`, page.url()).href, { waitUntil: 'commit' });
  const ready = await lineAfter('WF_EXCURSION ready', t0, 900000);
  const control = await until(() => window.wayfarerTouch && window.wayfarerTouch.scene ? true : null, 300000);
  const rec = { visit: label, ready_s: ready, control_s: control ? (Date.now() - t0) / 1000 : null, wire_mb: +((wire - w0) / 1e6).toFixed(2), served_from_cache: cached - c0 };
  await welcome();
  return rec;
}

const rec = { tag: TAG, switch: SWITCH, rounds: ROUNDS, date: new Date().toISOString(), class: 'EMU+SW', profile: 'phone 844x390 DPR 3, touch' };
try {
  await page.goto(BASE, { waitUntil: 'load' });
  rec.overview_wire_mb = +(wire / 1e6).toFixed(3);
  await tapSel('#go-interior');
  await page.waitForURL(/\/interior\/$/);
  rec.cold = await board('cold');
  await sleep(4000);
  rec.after_boarding = pss(profileDir);
  rec.rounds_detail = [];
  for (let i = 0; i < ROUNDS; i++) {
    const r = { round: i + 1 };
    let t0 = Date.now();
    if (SWITCH === 'touch') { const b = await button('exc.eva'); if (!b) throw new Error('no Outside button'); await tap(b[2][0] + b[2][2] / 2, b[2][1] + b[2][3] / 2); }
    else await key('F9');
    r.outside_s = await lineAfter('WF_EVA_OPS ready', t0, 600000);
    await sleep(4000);
    r.outside = pss(profileDir);
    t0 = Date.now();
    if (SWITCH === 'touch') { const b = await until(() => (window.wayfarerTouch?.buttons || []).find((b) => b[0] === 'evaops.exit') || null, 60000); await tap(b[2][0] + b[2][2] / 2, b[2][1] + b[2][3] / 2); }
    else await key('F8');
    r.inside_s = await lineAfter('WF_EXCURSION ready', t0, 600000);
    await sleep(4000);
    r.inside = pss(profileDir);
    rec.rounds_detail.push(r);
  }
  rec.session = await page.evaluate(() => window.wayfarerSession || null);
  await page.screenshot({ path: path.join(OUT, `${TAG}_walk.png`) });
  await tapSel('#exit');
  await page.waitForURL(/\/interior\/$/);
  rec.exit = { at: new URL(page.url()).pathname, nav: await page.evaluate(() => !!document.querySelector('#wos-bar .wos-nav')) };
  await sleep(2000);
  rec.after_exit = pss(profileDir);
  rec.repeat = await board('repeat');
  rec.repeat_session = await until(() => window.wayfarerSession || null, 10000);
} catch (e) {
  rec.error = String(e && e.stack || e);
}
rec.console_errors = lines.filter(([, t]) => t.startsWith('ERROR') || t.includes('SCRIPT ERROR')).map(([, t]) => t.slice(0, 200)).slice(0, 10);
fs.writeFileSync(path.join(OUT, `${TAG}.json`), JSON.stringify(rec, null, 1));
console.log(JSON.stringify(rec).slice(0, 3000));
await ctx.close();
fs.rmSync(profileDir, { recursive: true, force: true });
