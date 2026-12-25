// #204: one connected visit in a built site on an emulated phone: the walk opens cold, then rounds of walk -> spacewalk -> walk -> helm ->
// walk by the touch buttons. For every leg: press to ready, press to the first answer on the screen, the longest time the page stood still,
// the processor time of the game's own frame callback once the scene is settled, and the memory of the browser's processes.
// Class: EMU (phone emulation, shaped network) + SW (software WebGL). Compare two sites on one machine; never a phone's own time.
//
//   node lab/studies/journey-streaming/journey_bench.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --out <file.json>
//        [--rounds 3] [--settle 12] [--look 20 (s in the walk before the first press)] [--network far|none] [--shots <dir>]
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');

const option = (name, otherwise) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : otherwise; };
const BASE = option('base'), OUT = option('out'), ROUNDS = Number(option('rounds', 3)), SETTLE_S = Number(option('settle', 12)), LOOK_S = Number(option('look', 20)), SHOTS = option('shots');
const NETWORKS = { far: { offline: false, latency: 150, downloadThroughput: 60e6 / 8, uploadThroughput: 10e6 / 8 } };
const network = NETWORKS[option('network', 'far')];
const READY = { interior: 'WF_EXCURSION ready', exterior: 'WF_EVA_OPS ready', helm: 'WF_HELM ready' };
const ROUND = [['exc.eva', 'exterior'], ['evaops.exit', 'interior'], ['exc.helm', 'helm'], ['helm.inside', 'interior']];

function recordFrames() {
  const record = window.journey = { callbacks: [], still: [], last: 0 };
  const ask = window.requestAnimationFrame.bind(window);
  window.requestAnimationFrame = callback => ask(now => {
    const began = performance.now();
    if (record.last) record.still.push([record.last, began - record.last]);
    callback(now);
    record.last = performance.now();
    record.callbacks.push([began, record.last - began]);
  });
  document.addEventListener('DOMContentLoaded', () => {
    const answer = document.getElementById('going');
    if (answer) new MutationObserver(() => { if (!answer.hidden) ask(() => setTimeout(() => { record.answeredAt ||= Date.now(); })); }).observe(answer, { attributeFilter: ['hidden'] });
  });
}

function memoryMb(profileDir) {
  const processes = {};
  for (const pid of fs.readdirSync('/proc').filter(d => /^\d+$/.test(d))) {
    try {
      processes[pid] = { command: fs.readFileSync(`/proc/${pid}/cmdline`, 'utf8'), parent: fs.readFileSync(`/proc/${pid}/stat`, 'utf8').split(') ').pop().split(' ')[1] };
    } catch { }
  }
  const ours = new Set(Object.keys(processes).filter(p => processes[p].command.includes(profileDir)));
  for (let grew = true; grew;) {
    grew = false;
    for (const p in processes) if (!ours.has(p) && ours.has(processes[p].parent)) { ours.add(p); grew = true; }
  }
  const sum = { all: 0, page: 0 };
  for (const pid of ours) {
    try {
      const mb = Number(fs.readFileSync(`/proc/${pid}/smaps_rollup`, 'utf8').match(/^Pss:\s+(\d+)/m)[1]) * 1024 / 1e6;
      sum.all += mb;
      if (processes[pid].command.includes('--type=renderer')) sum.page += mb;
    } catch { }
  }
  return { all: Math.round(sum.all), page: Math.round(sum.page) };
}

const share = (values, q) => values.length ? +[...values].sort((a, b) => a - b)[Math.min(values.length - 1, Math.floor(q * values.length))].toFixed(1) : null;
const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-journey-'));
const context = await chromium.launchPersistentContext(profileDir, { viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
  args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info'] });
const page = context.pages()[0];
await page.addInitScript(recordFrames);
const cdp = await context.newCDPSession(page);
await cdp.send('Network.enable');
if (network) await cdp.send('Network.emulateNetworkConditions', network);
let wireBytes = 0;
cdp.on('Network.loadingFinished', e => { wireBytes += e.encodedDataLength; });
const lines = [], problems = [];
page.on('console', m => { lines.push([Date.now(), m.text()]); if (/ERROR|WF_TIMES/.test(m.text())) problems.push(m.text().slice(0, 600)); });
page.on('pageerror', e => problems.push(String(e).slice(0, 300)));
const until = async (what, limitS, poll = 100) => {
  for (const end = Date.now() + limitS * 1000; Date.now() < end;) { const value = await what(); if (value) return value; await page.waitForTimeout(poll); }
  throw new Error(`waited ${limitS} s for ${what}`);
};
const touch = () => page.evaluate(() => window.wayfarerTouch || null);
const button = async id => ((await touch())?.buttons || []).find(b => b[0] === id && b[2][2] > 0);
const tap = async ([x, y, w, h]) => {
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: x + w / 2, y: y + h / 2, id: 7 }] });
  await page.waitForTimeout(120);
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
};
const readyAfter = (perspective, at) => until(() => lines.find(([t, text]) => t >= at && text.startsWith(READY[perspective])), 300, 20);

async function passWelcome() {
  for (let i = 0; i < 4; i++) {
    const start = ((await touch())?.panel || []).find(([text]) => String(text).startsWith('Start'));
    if (!start) return;
    await page.waitForTimeout(600);
    await tap(start[1]);
    await page.waitForTimeout(1500);
  }
}

async function settled(name) {
  await page.waitForTimeout(4000);
  await page.evaluate(() => { window.journey.callbacks.length = 0; window.journey.still.length = 0; });
  await page.waitForTimeout(SETTLE_S * 1000);
  const { callbacks, still, slow } = await page.evaluate(() => ({ callbacks: window.journey.callbacks.map(c => c[1]), slow: window.journey.callbacks.filter(c => c[1] > 50).map(c => c.map(Math.round)), still: window.journey.still.map(c => c[1]) }));
  if (SHOTS) { fs.mkdirSync(SHOTS, { recursive: true }); await page.screenshot({ path: path.join(SHOTS, name + '.png'), timeout: 120000 }); }
  return { frames: callbacks.length, frame_cpu_ms: { p50: share(callbacks, 0.5), p95: share(callbacks, 0.95), max: share(callbacks, 1) },
           over_50_ms: callbacks.filter(ms => ms > 50).length, slow_frames_at_and_ms: slow, memory_mb: memoryMb(profileDir),
           heap_mb: await page.evaluate(() => Math.round(performance.memory.usedJSHeapSize / 1e6)) };
}

const result = { class: 'EMU+SW', date: new Date().toISOString(), base: BASE, rounds: ROUNDS, network: network || 'loopback', legs: [] };
try {
  const release = await (await fetch(new URL('release.json', BASE))).json();
  const pageOpened = Date.now();
  await page.goto(new URL(release.experiences.play.page, BASE).href + '?arg=--&arg=--touch-probe&arg=--graphics=low#interior', { waitUntil: 'commit' });
  const [readyAt] = await readyAfter('interior', pageOpened);
  await until(touch, 60);
  result.cold = { ready_ms: readyAt - pageOpened, wire_mb: +(wireBytes / 1e6).toFixed(2) };
  await passWelcome();
  Object.assign(result.cold, await settled('0_interior'));
  await page.waitForTimeout(LOOK_S * 1000);
  result.cold.wire_after_look_mb = +(wireBytes / 1e6).toFixed(2);
  for (let round = 1; round <= ROUNDS; round++) {
    for (const [press, perspective] of ROUND) {
      const from = await until(() => button(press), 60);
      const wireBefore = wireBytes;
      await page.evaluate(() => { window.journey.callbacks.length = 0; window.journey.still.length = 0; window.journey.answeredAt = 0; });
      const pressedAt = Date.now();
      await tap(from[2]);
      const [arrivedAt] = await readyAfter(perspective, pressedAt);
      await page.waitForTimeout(1500);
      const stalls = await page.evaluate(() => window.journey.callbacks.map(c => c[1]).filter(ms => ms > 50).map(Math.round));
      const leg = { round, to: perspective, ready_ms: arrivedAt - pressedAt,
                    answered_ms: (await page.evaluate(() => window.journey.answeredAt) || arrivedAt) - pressedAt, longest_frame_ms: Math.max(0, ...stalls), frames_over_50_ms: stalls.length,
                    stalled_ms: stalls.reduce((a, b) => a + b, 0), wire_mb: +((wireBytes - wireBefore) / 1e6).toFixed(2) };
      if (round === 1) await passWelcome();
      result.legs.push({ ...leg, ...await settled(`${round}_${perspective}_${press}`) });
      console.error(JSON.stringify(result.legs.at(-1)));
    }
  }
  result.session = await page.evaluate(() => { const { loads, switches, locate_ms, parts } = window.wayfarerSession; return { loads, switches, locate_ms, parts }; });
} catch (error) {
  result.error = String(error?.stack || error);
}
result.problems = problems.slice(0, 60);
fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(result, null, 1) + '\n');
console.log(JSON.stringify({ cold: result.cold, error: result.error, problems: result.problems.slice(0, 5) }));
await context.close();
fs.rmSync(profileDir, { recursive: true, force: true });
