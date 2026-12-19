import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const USAGE = 'node benchmark_check.mjs --base <site root URL> --out <dir> [--case full|cancel|no-play|replaced] [--profile desktop|phone] [--compare on|off] [--extended on|off]';
const arg = (name, fallback) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : fallback; };
const BASE = arg('base');
const OUT = arg('out');
if (!BASE || !OUT) { console.error(USAGE); process.exit(2); }
const CASE = arg('case', 'full');
const PROFILE = arg('profile', 'desktop');
const COMPARE = arg('compare', 'off') === 'on';
const EXTENDED = arg('extended', 'off') === 'on';
const PROFILES = {
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, isMobile: false, hasTouch: false },
  phone: { viewport: { width: 844, height: 390 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true },
};
const KEPT = { local: { 'wayfarer-graphics': 'low', wayfarer_controls: '[meta]\nschema=4\n' }, session: { wayfarerSession: '{"clock_s":42}' } };
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info'] });
const context = await browser.newContext({ ...PROFILES[PROFILE], acceptDownloads: true });
const page = await context.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(String(e).slice(0, 300)));
if (CASE === 'no-play') await page.route('**/play/play.json', (route) => route.fulfill({ status: 404, body: 'not found' }));
await page.goto(new URL('status/benchmark/', BASE).href);
await page.evaluate((kept) => {
  for (const [k, v] of Object.entries(kept.local)) localStorage.setItem(k, v);
  for (const [k, v] of Object.entries(kept.session)) sessionStorage.setItem(k, v);
}, KEPT);
const overflow = () => page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
const checks = [];
const check = (name, ok, detail) => { checks.push({ name, ok: !!ok, detail }); console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ' ' + JSON.stringify(detail) : ''}`); };
check('idle page has no horizontal overflow', !(await overflow()));
check('nothing loads before Run', !(await page.evaluate(() => performance.getEntriesByType('resource').some((e) => /play\/|explore\/|\.glb|\.wasm|\.pck/.test(e.name)))));
await page.screenshot({ path: path.join(OUT, `${CASE}_${PROFILE}_idle.png`) });
await page.click('#options > summary');
if (!COMPARE) await page.uncheck('#compare');
if (EXTENDED) await page.check('#extended');
await page.fill('#label', `benchmark check ${PROFILE}`);

const stills = [];
const watch = setInterval(async () => {
  const text = await page.textContent('#stage-now').catch(() => '');
  const m = /^(\d+)\/\d+ .*measuring/.exec(text || '');
  if (m && !stills.includes(m[1] + 'a')) {
    stills.push(m[1] + 'a');
    await page.screenshot({ path: path.join(OUT, `${CASE}_${PROFILE}_step${m[1]}_start.png`) }).catch(() => null);
    setTimeout(() => page.screenshot({ path: path.join(OUT, `${CASE}_${PROFILE}_step${m[1]}_later.png`) }).catch(() => null), 12000);
  }
}, 500);
const started = Date.now();
await page.click('#run');
if (CASE === 'cancel') {
  await page.waitForFunction(() => /^2\/.*measuring/.test(document.getElementById('stage-now').textContent), null, { timeout: 600000 });
  await page.screenshot({ path: path.join(OUT, `${CASE}_${PROFILE}_running.png`) });
  check('stage has no horizontal overflow while running', !(await overflow()));
  await page.click('#stage-cancel');
}
if (CASE === 'replaced') {
  await page.waitForFunction(() => /^1\/.*measuring/.test(document.getElementById('stage-now').textContent), null, { timeout: 600000 });
  await page.evaluate(() => { document.getElementById('frame').contentWindow.location.href = '../../status/'; });
  await page.waitForFunction(() => /^2\/.*measuring/.test(document.getElementById('stage-now').textContent), null, { timeout: 600000 });
  await page.click('#stage-cancel');
}
await page.waitForFunction(() => window.wayfarerBenchmark.report, null, { timeout: 3600000, polling: 1000 });
clearInterval(watch);
const report = await page.evaluate(() => window.wayfarerBenchmark.report);
const download = await Promise.all([page.waitForEvent('download'), page.click('#result a[download]')]).then(([d]) => d);
const saved = path.join(OUT, download.suggestedFilename());
await download.saveAs(saved);
const fromFile = JSON.parse(fs.readFileSync(saved, 'utf8'));
await page.screenshot({ path: path.join(OUT, `${CASE}_${PROFILE}_result.png`), fullPage: true });
const kept = await page.evaluate((keys) => ({ local: Object.fromEntries(keys.local.map((k) => [k, localStorage.getItem(k)])),
  session: Object.fromEntries(keys.session.map((k) => [k, sessionStorage.getItem(k)])) }), { local: Object.keys(KEPT.local), session: Object.keys(KEPT.session) });

check('downloaded JSON equals the shown report', JSON.stringify(fromFile) === JSON.stringify(report));
check('report names its schema and build', report.schema === 'wf-browser-benchmark/1' && 'git_revision' in report.build, report.build);
check('storage and session put back', JSON.stringify(kept) === JSON.stringify(KEPT), kept);
check('result page has no horizontal overflow', !(await overflow()));
check('automated run is never HW', !/HW/.test(report.evidence_class), report.evidence_class);
check('unavailable values are listed', report.unavailable.length > 0, report.unavailable);
const steps = report.summary;
if (CASE === 'full') {
  check('every step measured', steps.every((s) => s.result === 'measured' && s.valid), steps.map((s) => [s.step, s.result]));
  check('a complete run says so', report.status === 'complete' && report.valid_steps === report.planned_steps, [report.status, report.valid_steps, report.planned_steps]);
  check('every step has frame percentiles', steps.every((s) => s.p95_ms != null));
  const firstLook = report.steps.filter((s) => s.experience === 'firstlook');
  check('First Look redraws while it turns', firstLook.every((s) => (s.runtime.first_look || {}).draws_measured > 5), firstLook.map((s) => s.runtime.first_look));
  check('Godot steps ran pinned and with the benchmark argument', report.steps.filter((s) => s.experience !== 'firstlook').every((s) => s.settings && s.settings.graphics.pinned && /--benchmark/.test(s.url)));
  if (EXTENDED) {
    const ten = report.steps[report.steps.length - 1];
    check('the ten-minute walk keeps ten-second windows to the end', ten.frames.window_s >= 595 && ten.frames.windows.length >= 59 && ten.frames.drift, { window_s: ten.frames.window_s, windows: ten.frames.windows.length, drift: ten.frames.drift });
  }
  check('cache state is recorded for every step', steps.every((s) => ['cold', 'warm', 'mixed', 'unknown'].includes(s.cache)), steps.map((s) => s.cache));
}
if (CASE === 'cancel') {
  check('cancel ends the run with what was measured', report.status === 'cancelled' && steps.length === 2 && steps[1].result === 'not valid: cancelled' && steps[1].p95_ms == null && report.valid_steps === 1, steps.map((s) => [s.step, s.result]));
}
if (CASE === 'replaced') {
  check('a page that leaves mid-step is a failed step, never a measurement', /^not valid: failed: the measured page was replaced/.test(steps[0].result)
    && steps[0].p95_ms == null && !report.steps[0].frames, steps.map((s) => [s.step, s.result]));
  check('the run goes on after a replaced page', steps.length === 2 && steps[1].result === 'not valid: cancelled' && report.status === 'cancelled' && report.valid_steps === 0, steps.map((s) => [s.step, s.result]));
  check('the file name says the run is not complete', /_CANCELLED_/.test(download.suggestedFilename()), download.suggestedFilename());
}
if (CASE === 'no-play') {
  check('without the interactive build, Godot steps fail plainly and First Look still runs',
    steps.filter((s) => s.step.startsWith('First Look')).every((s) => s.result === 'measured')
    && steps.filter((s) => !s.step.startsWith('First Look')).every((s) => /interactive build/.test(s.result)), steps.map((s) => [s.step, s.result]));
}
check('no page errors', errors.length === 0, errors);
const summary = { case: CASE, profile: PROFILE, compare: COMPARE, wall_s: Math.round((Date.now() - started) / 1000), status: report.status,
  evidence_class: report.evidence_class, summary: steps, checks, fails: checks.filter((c) => !c.ok).map((c) => c.name) };
fs.writeFileSync(path.join(OUT, `${CASE}_${PROFILE}_check.json`), JSON.stringify(summary, null, 1));
console.log(JSON.stringify({ case: CASE, profile: PROFILE, wall_s: summary.wall_s, fails: summary.fails }));
await browser.close();
process.exit(summary.fails.length ? 1 : 0);
