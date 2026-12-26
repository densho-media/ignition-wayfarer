// One visit of one build in an emulated phone with software rendering (EMU+SW), by the touch buttons:
// node visit.mjs --site <dir> --out <json> [--args "--parts=lists"] [--start interior] [--legs exterior,interior,helm,interior] [--still 3] [--step 1] [--shots <prefix>] [--memory 1] [--calls 1] [--series 1]
// --walk '{"on":"RING_A","at":[..],"heading":[..]}' starts the walk there; --sound 1 lets the page's sound run.
// --place AIRLOCK starts suited-up ready in the EVA airlock and changes there, through the inner hatch.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const option = (name, otherwise) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : otherwise; };
const SITE = path.resolve(option('site')), OUT = option('out'), START = option('start', 'interior'), STILL_S = +option('still', 3), SHOTS = option('shots', '');
const LEGS = option('legs', 'exterior,interior,helm,interior').split(',').filter(Boolean);
const ARGS = option('args', '').split(' ').filter(Boolean);
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json' };
const READY = { interior: 'WF_EXCURSION ready', exterior: 'WF_EVA_OPS ready', helm: 'WF_HELM ready' };
const PLACE = option('place', '');
const WAY = { interior: { exterior: PLACE ? 'exc.use' : 'exc.eva', helm: 'exc.helm' }, exterior: { interior: PLACE ? 'evaops.go' : 'evaops.exit' }, helm: { interior: 'helm.inside' } };

const server = http.createServer((ask, answer) => {
  const file = path.join(SITE, decodeURIComponent(ask.url.split('?')[0]));
  if (!fs.existsSync(file) || fs.statSync(file).isDirectory()) return answer.writeHead(404).end();
  answer.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream', 'content-length': fs.statSync(file).size, 'cache-control': 'max-age=600' });
  fs.createReadStream(file).pipe(answer);
}).listen(0);
const base = `http://127.0.0.1:${server.address().port}/`;
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', ...(option('sound') ? ['--autoplay-policy=no-user-gesture-required'] : [])] });
const context = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
const here = path.dirname(new URL(import.meta.url).pathname);
if (option('memory')) await context.addInitScript({ path: path.join(here, 'ledger.js') });
await context.addInitScript({ path: path.join(here, '../../../web/play/phone-probe.js') });
if (option('calls')) await context.addInitScript({ path: path.join(here, 'calls.js') });
const WALK = option('walk') ? JSON.parse(option('walk')) : PLACE ? { on: PLACE } : null;
if (WALK) await context.addInitScript(walk => { try { if (!sessionStorage.wayfarerSession) sessionStorage.wayfarerSession = JSON.stringify({ schema: 1, clock_s: 60, walk }); } catch {} }, WALK);
const page = await context.newPage(), devtools = await context.newCDPSession(page);
const sleep = ms => new Promise(go => setTimeout(go, ms));
const ask = (f, given) => page.evaluate(f, given);
async function until(f, given, seconds, what) {
  for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(25)) { const got = await ask(f, given); if (got) return got; }
  throw new Error('waited in vain for ' + what);
}
const now = () => ask(() => performance.now());
async function welcomed() {
  for (let i = 0; i < 4; i++) {
    const start = await ask(() => window.wfProbe.panel('Start'));
    if (!start) return;
    await sleep(400);
    await ask(b => { window.wfProbe.tap(b); }, start);
    await sleep(1200);
  }
}
const mb = v => +(v / 1e6).toFixed(1);
async function memory() {
  await devtools.send('HeapProfiler.collectGarbage');
  const js = await devtools.send('Runtime.getHeapUsage');
  const own = await ask(() => window.wfMemory ? { game: window.wfMemory.heap()?.inUse, graphics: window.wfMemory.ledger().total } : { game: 0, graphics: 0 });
  return { game: mb(own.game), graphics: mb(own.graphics), page_buffers: mb(js.backingStorageSize ?? 0) };
}
async function atRest() {
  const from = await now();
  await sleep(STILL_S * 1000);
  const rest = { still: await ask(f => window.wfProbe.spread(f), from) };
  if (option('step')) {
    await ask(() => { window.wfProbe.holdDrawing = true; });
    await sleep(600);
    const held = await now();
    await sleep(STILL_S * 1000);
    rest.held = await ask(f => window.wfProbe.spread(f), held);
    await ask(() => { window.wfProbe.holdDrawing = false; });
  }
  if (option('memory')) rest.memory = await memory();
  return rest;
}
const picture = async name => { if (SHOTS) await page.screenshot({ path: `${SHOTS}_${name}.png` }); };

const visit = { class: 'EMU+SW', site: path.basename(SITE), args: ARGS, start: START, legs: [] };
try {
  const release = JSON.parse(fs.readFileSync(path.join(SITE, 'release.json')));
  const args = ['--', '--touch-probe', '--probe', ...ARGS].filter(a => a !== '--probe' || !option('old'));
  if (!ARGS.some(a => a.startsWith('--graphics'))) args.push('--graphics=low');
  await page.goto(base + release.experiences.play.page + '?' + args.map(a => 'arg=' + a).join('&') + '#' + START, { waitUntil: 'commit' });
  const ready = await until(r => window.wfProbe?.said(r), READY[START], 90, START);
  await until(() => window.wayfarerTouch && (window.wayfarerTouch.buttons.length || window.wayfarerTouch.panel.length), null, 30, 'buttons');
  await ask(() => { window.wfProbe.drag(500, 120, 60, 0, 200); });
  const control = await until(r => window.wfProbe.answered.find(a => a[0] > r)?.[1], ready, 30, 'first touch');
  visit.cold = { ready: Math.round(ready), control: Math.round(control), programs: await ask(() => window.wfProbe.programs) };
  await welcomed();
  await sleep(+option('dwell', 13) * 1000);
  visit.rest = await atRest();
  await picture('0_' + START);
  let at = START;
  for (const [i, to] of LEGS.entries()) {
    const button = await until(id => window.wfProbe.button(id), WAY[at][to], 40, 'the way to ' + to);
    const programs = await ask(() => window.wfProbe.programs), pressed = await now();
    await ask(b => { window.wfProbe.tap(b); }, button);
    const opened = await until(([r, p]) => window.wfProbe.said(r, p), [READY[to], pressed], 90, to);
    await ask(() => { window.wfProbe.drag(500, 120, 60, 0, 200); });
    const handled = await until(r => window.wfProbe.answered.find(a => a[0] > r)?.[1], opened, 60, 'a touch in ' + to);
    await sleep(1500);
    const change = await ask(([a, b]) => window.wfProbe.spread(a, b), [pressed, await now()]);
    const slowest = await ask(p => window.wfProbe.frames.filter(f => f[0] > p && f[1] - f[0] > 200).map(f => [Math.round(f[0] - p), Math.round(f[1] - f[0]), f[2]]), pressed);
    const leg = { to, ready: Math.round(opened - pressed), handled: Math.round(handled - pressed), longest_step: change.step.longest, longest_gap: change.gap.longest, programs: await ask(() => window.wfProbe.programs) - programs, slowest };
    at = to;
    await welcomed();
    await sleep(2000);
    Object.assign(leg, await atRest());
    await picture(`${i + 1}_${to}`);
    if (option('series')) leg.series = await ask(p => window.wfProbe.frames.filter(f => f[0] > p).map((f, i, all) => [Math.round(f[0] - p), Math.round(f[1] - f[0]), i ? Math.round(f[0] - all[i - 1][0]) : 0, f[2]]), pressed);
    visit.legs.push(leg);
  }
  visit.session = await ask(() => { const s = window.wayfarerSession || {}; return { parts_on: s.parts_on, seen: s.seen, changes: s.changes, kept: s.kept_views, clock_s: s.clock_s }; });
  if (option('calls')) visit.calls = await ask(() => window.wfCalls.steps);
} catch (e) { visit.error = String(e.message).slice(0, 500); await picture('error').catch(() => {}); }
visit.errors = await ask(() => window.wfProbe.errors.slice(0, 10)).catch(() => []);
visit.lines = await ask(() => window.wfProbe.lines.filter(l => !/ready/.test(l[1])).slice(0, 12).map(l => [Math.round(l[0]), l[1].slice(0, 300)])).catch(() => []);
fs.writeFileSync(OUT, JSON.stringify(visit, null, 1));
const brief = r => r ? `gap ${r.still.gap.p50}/${r.still.gap.p95} step ${r.held?.step.p50 ?? '-'} draws ${r.still.draws}` : '';
console.log(path.basename(OUT), visit.error || 'ok', 'control', visit.cold?.control, brief(visit.rest), '|', visit.legs.map(l => `${l.to} ${l.ready}/${l.handled} long ${l.longest_step} prog ${l.programs} ${brief(l)}`).join(' | '), visit.errors.map(e => e[1].slice(0, 200)).join(' ; '));
await browser.close();
server.close();
