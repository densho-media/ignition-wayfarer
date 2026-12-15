// #126: one cold Chromium run (SwiftShader, 1280 x 800 at DPR 1) of one bench page: a Godot variant's web export (godot/bench.gd) or the
// three.js page (three/) with one GLB. Records the page's own result, the bytes on the wire, the time to the result and the PSS of the
// run's Chromium processes after the ship is loaded and drawn; the three.js page also leaves one still per view.
// Evidence: SW (SwiftShader on the container's CPU cores), relative only. Lab code: nothing in the build reads it.
//
//   node bench.mjs --url 'http://127.0.0.1:8770/current/web/index.html' --out <file.json> [--args '--frames=40 --warm=10']
//   node bench.mjs --url 'http://127.0.0.1:8770/three/index.html?glb=docked-meshopt.glb' --out <file.json> --stills <dir>
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const URL_ = arg('url'), OUT = arg('out'), STILLS = arg('stills'), ARGS = (arg('args', '--frames=40 --warm=10')).split(' ').filter(Boolean);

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
  let total = 0, renderer = 0, gpu = 0;
  for (const pid of ours) {
    try {
      const v = Number((fs.readFileSync(`/proc/${pid}/smaps_rollup`, 'utf8').match(/^Pss:\s+(\d+)/m) || [, 0])[1]) * 1024;
      total += v;
      if (procs[pid].cmd.includes('--type=renderer')) renderer += v;
      if (procs[pid].cmd.includes('--type=gpu-process')) gpu += v;
    } catch { }
  }
  return { total_mb: +(total / 1e6).toFixed(0), renderer_mb: +(renderer / 1e6).toFixed(0), gpu_mb: +(gpu / 1e6).toFixed(0) };
}

const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-lod-'));
const ctx = await chromium.launchPersistentContext(profileDir, {
  viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1,
  args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const page = ctx.pages()[0] || await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
await cdp.send('Network.enable');
let wire = 0;
cdp.on('Network.loadingFinished', (e) => { wire += e.encodedDataLength; });
const lines = [];
const errors = [];
page.on('console', (m) => { lines.push(m.text()); if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push(String(e)));
await page.addInitScript((a) => { window.WF_BENCH_ARGS = a; }, ARGS);
const t0 = Date.now();
await page.goto(URL_);
const rec = { url: URL_, args: ARGS };
if (URL_.includes('/three/')) {
  if (STILLS) fs.mkdirSync(STILLS, { recursive: true });
  for (;;) {
    const state = await page.waitForFunction(() => window.WF_BENCH || window.WF_STILL, null, { timeout: 900000, polling: 200 }).then((h) => h.jsonValue());
    if (typeof state === 'object') { rec.page = state; break; }
    if (STILLS) await page.screenshot({ path: path.join(STILLS, `${state}.png`) });
    if (state === 'exterior_far') rec.pss_mid = pss(profileDir);
    await page.evaluate(() => { const r = window.WF_ACK; window.WF_STILL = null; r(); });
  }
} else {
  await page.waitForFunction(() => window.WF_BENCH_DONE === true, null, { timeout: 1800000, polling: 500 });
  const line = lines.find((l) => l.startsWith('WF_BENCH '));
  rec.page = JSON.parse(line.slice(9));
}
rec.seconds_to_result = (Date.now() - t0) / 1000;
rec.pss = pss(profileDir);
rec.wire_bytes = wire;
rec.errors = errors.filter((e) => !/favicon/.test(e)).slice(0, 10);
await ctx.close();
fs.rmSync(profileDir, { recursive: true, force: true });
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(rec, null, 1) + '\n');
console.log(JSON.stringify({ out: OUT, seconds: rec.seconds_to_result, pss: rec.pss, errors: rec.errors.length }));
