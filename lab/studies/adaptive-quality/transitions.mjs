import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const USAGE = 'node transitions.mjs --base <site root URL> --out <dir> [--cycles 4] [--hold 25] [--profile phone|desktop] [--graphics <setting>]';
const arg = (name, fallback) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : fallback; };
const BASE = arg('base');
const OUT = arg('out');
if (!BASE || !OUT) { console.error(USAGE); process.exit(2); }
const CYCLES = Number(arg('cycles', 4));
const HOLD_S = Number(arg('hold', 25));
const PROFILE = arg('profile', 'phone');
const GRAPHICS = arg('graphics', '');
const PROFILES = {
  phone: { viewport: { width: 844, height: 390 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, isMobile: false, hasTouch: true },
};
fs.mkdirSync(OUT, { recursive: true });

const FRAME_RECORDER = `(() => {
  window.__wfFrames = [];
  let last = performance.now();
  const tick = (t) => { window.__wfFrames.push(t - last); last = t; requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
})();`;

function percentile(values, q) {
  if (!values.length) return null;
  const s = [...values].sort((a, b) => a - b);
  return Math.round(s[Math.min(s.length - 1, Math.max(0, Math.ceil(q * s.length) - 1))] * 10) / 10;
}

function chromiumPssMb() {
  let total = 0;
  for (const pid of fs.readdirSync('/proc').filter((d) => /^\d+$/.test(d))) {
    try {
      if (!/chrom|headless_shell/.test(fs.readFileSync(`/proc/${pid}/cmdline`, 'utf8'))) continue;
      total += Number((fs.readFileSync(`/proc/${pid}/smaps_rollup`, 'utf8').match(/^Pss:\s+(\d+)/m) || [, 0])[1]) * 1024;
    } catch { }
  }
  return Math.round(total / 1e6);
}

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const context = await browser.newContext(PROFILES[PROFILE]);
const page = await context.newPage();
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
const release = await (await fetch(new URL('release.json', BASE))).json();
const playPage = release.experiences.play.page;
const extra = GRAPHICS ? `&arg=--graphics=${GRAPHICS}` : '';
const t0 = Date.now();
await page.goto(new URL(playPage, BASE).href + `?arg=--&arg=--touch-probe&arg=--excursion${extra}`);
const state = () => page.evaluate(() => window.wayfarerTouch || null);
const until = async (pred, limitS) => {
  const end = Date.now() + limitS * 1000;
  while (Date.now() < end) { const s = await state(); if (s && pred(s)) return s; await page.waitForTimeout(500); }
  return null;
};
const button = (s, id) => (s?.buttons || []).find((b) => b[0] === id);
const tap = async (r) => { await page.touchscreen.tap(r[0] + r[2] / 2, r[1] + r[3] / 2); };
const sceneName = (s) => (s?.scene || {}).scene;

let s = await until((x) => x.mode === 'welcome' && x.panel?.length, 600);
const toControl_s = (Date.now() - t0) / 1000;
for (let i = 0; i < 3 && s && s.mode !== ''; i++) {
  const r = (s.panel || []).find((p) => p[0].startsWith('Start with tips'));
  if (r) { await page.waitForTimeout(1000); await tap(r[1]); }
  s = await until((x) => x.mode === '' && x.intro_done, 30) || await state();
}
await page.evaluate(FRAME_RECORDER);

const legs = [];
async function hold(label, switchS) {
  await page.evaluate(() => { window.__wfFrames = []; });
  const samples = [];
  for (let t = 0; t < HOLD_S; t += 5) {
    await page.waitForTimeout(5000);
    const q = await state();
    samples.push({ t_s: t + 5, scale_3d: q?.scale_3d, quality: q?.quality ? { mode: q.quality.mode, rung: q.quality.rung, lod_px: q.quality.lod_px, p95_ms: q.quality.p95_ms } : null });
  }
  const frames = await page.evaluate(() => window.__wfFrames.slice(1));
  const last = await state();
  const leg = { leg: label, switch_s: switchS, frames: frames.length, p50_ms: percentile(frames, 0.5), p95_ms: percentile(frames, 0.95),
    pss_mb: chromiumPssMb(), scale_3d: last?.scale_3d, quality: last?.quality || null, samples };
  legs.push(leg);
  await page.screenshot({ path: path.join(OUT, `${legs.length}_${label}.png`), timeout: 120000 });
  console.log(JSON.stringify({ leg: label, switch_s: switchS, p50_ms: leg.p50_ms, p95_ms: leg.p95_ms, pss_mb: leg.pss_mb, scale_3d: leg.scale_3d, rung: leg.quality?.rung }));
}

await hold('walk', 0);
for (let c = 0; c < CYCLES; c++) {
  let t = Date.now();
  await tap(button(await state(), 'exc.eva')[2]);
  s = await until((x) => sceneName(x) === 'eva_ops' && button(x, 'evaops.exit') && x.mode === '', 600);
  if (!s) {
    const w = await until((x) => x.mode === 'welcome' && x.panel?.length, 5);
    if (w) { await tap(w.panel.find((p) => p[0].startsWith('Start'))[1]); s = await until((x) => sceneName(x) === 'eva_ops' && button(x, 'evaops.exit') && x.mode === '', 60); }
  }
  if (!s) throw new Error(`cycle ${c}: Outside did not open EVA`);
  await hold(`outside_${c + 1}`, (Date.now() - t) / 1000);
  t = Date.now();
  await tap(button(await state(), 'evaops.exit')[2]);
  s = await until((x) => sceneName(x) === 'excursion' && button(x, 'exc.eva'), 600);
  if (!s) throw new Error(`cycle ${c}: Inside did not bring the walk back`);
  await hold(`inside_${c + 1}`, (Date.now() - t) / 1000);
}
const record = { profile: PROFILE, graphics: GRAPHICS || 'default', base: BASE, class: 'EMU+SW', to_welcome_s: toControl_s, cycles: CYCLES, hold_s: HOLD_S,
  legs, errors: errors.slice(0, 20), log: (await state())?.quality?.steps || null };
fs.writeFileSync(path.join(OUT, 'transitions.json'), JSON.stringify(record, null, 2));
await browser.close();
