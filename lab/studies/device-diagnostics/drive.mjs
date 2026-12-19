import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const HERE = path.dirname(fileURLToPath(import.meta.url));
const PROBE_SRC = fs.readFileSync(path.join(HERE, '../../../web/status/benchmark/probe.js'), 'utf8');
const HARNESS_BUNDLE = path.join(HERE, 'harness.bundle.js');

const USAGE = `node drive.mjs --base <site root URL> --experience firstlook|interior|exterior|helm --out <dir>
  [--profile phone|desktop] [--seconds 60] [--runs cold,warm] [--cpu 1] [--touch-probe on|off, or one per run: on,off]
  [--graphics auto|high|medium|low] [--via direct|harness] [--cdp <endpoint of a browser started with remote debugging>] [--label <text>] [--class HW|EMU]`;
const arg = (name, fallback) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : fallback; };
const EXPERIENCES = ['firstlook', 'interior', 'exterior', 'helm'];
const GRAPHICS_SETTINGS = ['auto', 'high', 'medium', 'low'];
const BASE = arg('base');
const EXPERIENCE = arg('experience', 'interior');
const OUT = arg('out');
if (!BASE || !OUT || !EXPERIENCES.includes(EXPERIENCE)) { console.error(USAGE); process.exit(2); }
const PROFILE = arg('profile', 'phone');
const SECONDS = Number(arg('seconds', 60));
const RUNS = arg('runs', 'cold,warm').split(',');
const CPU_THROTTLE = Number(arg('cpu', 1));
const TOUCH_PROBE_BY_RUN = arg('touch-probe', 'on').split(',').map((v) => v === 'on');
let TOUCH_PROBE = TOUCH_PROBE_BY_RUN[0];
const GRAPHICS = arg('graphics', '');
if (GRAPHICS && !GRAPHICS_SETTINGS.includes(GRAPHICS)) { console.error(USAGE); process.exit(2); }
const VIA = arg('via', 'direct');
const CDP = arg('cdp', '');
const LABEL = arg('label', CDP ? 'attached browser' : `local chromium ${PROFILE}`);
const DECLARED_CLASS = arg('class', CDP ? 'HW' : 'EMU');
const WARM_UP_MS = 6000;
const CONTROL_TIMEOUT_MS = 900000;
const HASHES = { interior: '#interior', exterior: '#exterior', helm: '#helm' };
const PROFILES = {
  phone: { viewport: { width: 844, height: 390 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, isMobile: false, hasTouch: false },
};
const SETUP_KEYS = ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', ' ', 'Shift', 'Comma', 'Period', 'Digit9', 'KeyQ', 'KeyE', 'KeyR', 'KeyF', 'KeyC'];
fs.mkdirSync(OUT, { recursive: true });

function chromiumMemoryByProcessType(profileDir) {
  const procs = {};
  for (const pid of fs.readdirSync('/proc').filter((d) => /^\d+$/.test(d))) {
    try {
      const cmd = fs.readFileSync(`/proc/${pid}/cmdline`, 'utf8');
      const ppid = fs.readFileSync(`/proc/${pid}/stat`, 'utf8').split(') ')[1].split(' ')[1];
      procs[pid] = { cmd, ppid };
    } catch { }
  }
  const ours = new Set(Object.keys(procs).filter((p) => procs[p].cmd.includes(profileDir) && !procs[p].cmd.includes('--type=')));
  for (let grew = true; grew;) {
    grew = false;
    for (const p in procs) if (!ours.has(p) && ours.has(procs[p].ppid)) { ours.add(p); grew = true; }
  }
  const pss = {};
  for (const pid of ours) {
    const type = (procs[pid].cmd.match(/--type=([a-z-]+)/) || [, 'browser'])[1];
    try {
      const rollup = fs.readFileSync(`/proc/${pid}/smaps_rollup`, 'utf8');
      pss[type] = (pss[type] || 0) + Number((rollup.match(/^Pss:\s+(\d+)/m) || [, 0])[1]) * 1024;
    } catch { }
  }
  return pss;
}

async function openBrowser() {
  if (CDP) {
    const browser = await chromium.connectOverCDP(CDP);
    const context = browser.contexts()[0] || await browser.newContext();
    return { context, profileDir: null, close: () => browser.close() };
  }
  const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-diag-'));
  const context = await chromium.launchPersistentContext(profileDir, {
    ...PROFILES[PROFILE], args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info'],
  });
  return { context, profileDir, close: async () => { await context.close(); fs.rmSync(profileDir, { recursive: true, force: true }); } };
}

const until = async (fn, timeoutMs) => {
  const end = Date.now() + timeoutMs;
  while (Date.now() < end) { const v = await fn().catch(() => null); if (v) return v; await new Promise((r) => setTimeout(r, 250)); }
  return null;
};

function playFrame(page) {
  return VIA === 'harness' ? page.frames().find((f) => f.url().includes(EXPERIENCE === 'firstlook' ? '/explore/' : '/play/') && f !== page.mainFrame()) : page.mainFrame();
}

function engineQuery() {
  const args = [...(TOUCH_PROBE ? ['--touch-probe'] : []), ...(GRAPHICS ? [`--graphics=${GRAPHICS}`] : [])];
  return args.length ? '?' + ['--', ...args].map((a) => 'arg=' + a).join('&') : '';
}

async function playUrl() {
  if (EXPERIENCE === 'firstlook') return new URL('explore/', BASE).href;
  const play = await (await fetch(new URL('play/play.json', BASE))).json();
  return new URL('play/' + play.entry + engineQuery() + HASHES[EXPERIENCE], BASE).href;
}

async function usesTouch(page) {
  return CDP ? page.evaluate(() => matchMedia('(pointer: coarse)').matches) : PROFILES[PROFILE].hasTouch;
}

async function viewport(page) {
  return page.viewportSize() || page.evaluate(() => ({ width: innerWidth, height: innerHeight }));
}

async function dragArea(page) {
  if (EXPERIENCE === 'firstlook') {
    const r = await playFrame(page).evaluate(() => document.getElementById('view').getBoundingClientRect().toJSON());
    return { x0: r.x + r.width * 0.5, y0: r.y + r.height * 0.5, swing: r.width * 0.2 };
  }
  const { width, height } = await viewport(page);
  return EXPERIENCE === 'interior' ? { x0: 110, y0: height - 90, swing: 0 } : { x0: width * 0.72, y0: height * 0.55, swing: 60 };
}

async function clearSiteData(page, cdp) {
  await cdp.send('Network.clearBrowserCache');
  await cdp.send('Storage.clearDataForOrigin', { origin: new URL(BASE).origin, storageTypes: 'all' });
}

async function answerFirstDialog(page, cdp) {
  const touch = await usesTouch(page);
  let answers = 0;
  for (let attempt = 0; attempt < SETUP_KEYS.length + 4; attempt++) {
    const frame = playFrame(page);
    const s = frame && await frame.evaluate(() => ({ blocked: window.__wfDiagState?.blockedBy, control: window.__wfDiagState?.milestonesMs.control != null,
      panel: (window.wayfarerTouch && window.wayfarerTouch.panel) || [] })).catch(() => null);
    if (!s || s.control || !s.blocked) return answers;
    const welcome = s.panel.find(([text]) => String(text).startsWith('Start with tips'));
    if (welcome) {
      const [x, y, w, h] = welcome[1];
      if (touch) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: x + w / 2, y: y + h / 2, id: 7 }] }); await page.waitForTimeout(250); await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); }
      else await page.mouse.click(x + w / 2, y + h / 2);
    } else {
      await page.keyboard.press(SETUP_KEYS[answers % SETUP_KEYS.length], { delay: 150 });
    }
    answers++;
    await page.waitForTimeout(1200);
  }
  return answers;
}

async function holdInput(page, cdp, seconds) {
  const touch = await usesTouch(page);
  const walk = EXPERIENCE === 'interior';
  const { x0, y0, swing } = await dragArea(page);
  if (touch) await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: x0, y: y0, id: 1 }] });
  else { await page.mouse.move(x0, y0); await page.mouse.down(); }
  const end = Date.now() + seconds * 1000;
  for (let k = 0; Date.now() < end; k++) {
    const x = walk ? x0 : x0 + swing * Math.sin(k / 6), y = walk ? y0 - 64 : y0;
    if (touch) await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x, y, id: 1 }] });
    else await page.mouse.move(x, y);
    await page.waitForTimeout(250);
  }
  if (touch) await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  else await page.mouse.up();
}

async function directRun(page, cdp, url) {
  await page.goto('about:blank');
  const t0 = Date.now();
  await page.goto(url, { waitUntil: 'commit' });
  const frame = () => page.mainFrame();
  await until(() => frame().evaluate(() => window.__wfDiagState?.blockedBy || window.__wfDiagState?.milestonesMs.control != null || window.__wfDiagState?.milestonesMs.failed != null), CONTROL_TIMEOUT_MS);
  const answers = await answerFirstDialog(page, cdp);
  const control = await until(() => frame().evaluate(() => window.__wfDiagState?.milestonesMs.control != null), 60000);
  await page.waitForTimeout(WARM_UP_MS);
  await frame().evaluate(() => wfDiag.mark(window, 'measure_start'));
  await holdInput(page, cdp, SECONDS);
  await frame().evaluate(() => wfDiag.mark(window, 'measure_end'));
  const record = await frame().evaluate((extra) => wfDiag.snapshot(window, extra), {
    tool: 'driver', label: LABEL, declaredClass: DECLARED_CLASS, emulated: !CDP,
    settings: { graphics_requested: GRAPHICS || 'default', seconds: SECONDS, warm_up_s: WARM_UP_MS / 1000, profile: CDP ? 'attached' : PROFILE, cpu_throttle: CPU_THROTTLE, frame: 'top', reached_control: !!control, dialog_answers: answers },
  });
  record.extra = { wall_s: (Date.now() - t0) / 1000 };
  return record;
}

async function harnessRun(page, cdp, index) {
  const t0 = Date.now();
  if (index === 0) {
    await page.goto(BASE, { waitUntil: 'load' });
    await page.addScriptTag({ path: HARNESS_BUNDLE });
  } else {
    await page.evaluate(() => window.wfDiagHarness.show());
  }
  const recordPromise = page.evaluate((options) => window.wfDiagHarness.measure(options), {
    experience: EXPERIENCE, graphics: GRAPHICS, seconds: SECONDS, declaredClass: DECLARED_CLASS, touchProbe: TOUCH_PROBE, label: LABEL, notes: 'driven through the bookmarklet harness',
  });
  const reached = await until(async () => {
    const f = playFrame(page);
    return f && f.evaluate(() => window.__wfDiagState?.blockedBy || window.__wfDiagState?.milestonesMs.control != null || window.__wfDiagState?.milestonesMs.failed != null);
  }, CONTROL_TIMEOUT_MS);
  const answers = reached ? await answerFirstDialog(page, cdp) : 0;
  await until(async () => playFrame(page)?.evaluate(() => window.__wfDiagState?.milestonesMs.measure_start != null), 120000);
  await holdInput(page, cdp, SECONDS);
  const record = await recordPromise;
  record.extra = { wall_s: (Date.now() - t0) / 1000, dialog_answers: answers };
  return record;
}

const browser = await openBrowser();
const page = browser.context.pages()[0] || await browser.context.newPage();
const cdp = await browser.context.newCDPSession(page);
if (CPU_THROTTLE > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: CPU_THROTTLE });
if (VIA === 'direct') await browser.context.addInitScript({ content: `${PROBE_SRC};wfDiag.install(window, ${JSON.stringify(EXPERIENCE)});` });
for (const [index, name] of RUNS.entries()) {
  TOUCH_PROBE = TOUCH_PROBE_BY_RUN[Math.min(index, TOUCH_PROBE_BY_RUN.length - 1)];
  const url = await playUrl();
  if (name === 'cold') await clearSiteData(page, cdp);
  const record = VIA === 'harness' ? await harnessRun(page, cdp, index) : await directRun(page, cdp, url);
  if (browser.profileDir) record.extra.pss_bytes = chromiumMemoryByProcessType(browser.profileDir);
  if (record.extra.pss_bytes) record.extra.pss_total = Object.values(record.extra.pss_bytes).reduce((a, b) => a + b, 0);
  record.extra.requested_run = name;
  const tag = `${VIA}_${EXPERIENCE}_${CDP ? 'attached' : PROFILE}${GRAPHICS ? `_gfx-${GRAPHICS}` : ''}${CPU_THROTTLE > 1 ? `_cpu${CPU_THROTTLE}` : ''}${TOUCH_PROBE ? '' : '_noprobe'}_${SECONDS}s_${index}-${name}`;
  await page.screenshot({ path: path.join(OUT, `${tag}.png`) }).catch(() => null);
  fs.writeFileSync(path.join(OUT, `${tag}.json`), JSON.stringify(record, null, 1));
  const m = record.frames.measured || {};
  console.log(JSON.stringify({ tag, class: record.evidence_class, cache: record.cache, control_s: record.timeline_ms.control / 1000, p50: m.p50_ms, p95: m.p95_ms, draws: record.runtime.first_look?.draws_measured, drift: record.frames.drift, wasm_heap: record.memory.wasm_heap_peak, pss: record.extra.pss_total }));
}
await browser.close();
