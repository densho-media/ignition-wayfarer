// What a hidden tab still does, EMU+SW: node hidden.mjs --site <dir> --out <json> [--args "..."] [--start interior] [--watch 10]
import { createRequire } from 'node:module';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const option = (name, otherwise) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : otherwise; };
const SITE = path.resolve(option('site')), ARGS = option('args', '').split(' ').filter(Boolean), START = option('start', 'interior'), WATCH_S = +option('watch', 10);
const READY = { interior: 'WF_EXCURSION ready', exterior: 'WF_EVA_OPS ready', helm: 'WF_HELM ready' };
const server = http.createServer((ask, answer) => {
  const file = path.join(SITE, decodeURIComponent(ask.url.split('?')[0]));
  if (!fs.existsSync(file) || fs.statSync(file).isDirectory()) return answer.writeHead(404).end();
  const type = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm' }[path.extname(file)] || 'application/octet-stream';
  answer.writeHead(200, { 'content-type': type, 'content-length': fs.statSync(file).size });
  fs.createReadStream(file).pipe(answer);
}).listen(0);
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const context = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true });
await context.addInitScript({ path: path.join(path.dirname(new URL(import.meta.url).pathname), '../../../web/play/phone-probe.js') });
await context.addInitScript(() => {
  let hidden = false;
  Object.defineProperty(document, 'hidden', { get: () => hidden });
  Object.defineProperty(document, 'visibilityState', { get: () => hidden ? 'hidden' : 'visible' });
  window.hideTab = on => { hidden = on; document.dispatchEvent(new Event('visibilitychange')); };
});
const page = await context.newPage(), devtools = await context.newCDPSession(page);
const sleep = ms => new Promise(go => setTimeout(go, ms)), ask = (f, given) => page.evaluate(f, given);
const seen = { site: path.basename(SITE), args: ARGS, start: START };
const busy = async () => Object.fromEntries((await devtools.send('Performance.getMetrics')).metrics.filter(m => /TaskDuration|ScriptDuration/.test(m.name)).map(m => [m.name, m.value]));
async function watched() {
  const from = await ask(() => [window.wfProbe.wakes, window.wfProbe.frames.length, performance.now()]), before = await busy();
  await sleep(WATCH_S * 1000);
  const to = await ask(() => [window.wfProbe.wakes, window.wfProbe.frames.length, performance.now()]), after = await busy();
  const s = (to[2] - from[2]) / 1000;
  return { timers_per_s: +((to[0] - from[0]) / s).toFixed(2), frames_per_s: +((to[1] - from[1]) / s).toFixed(2), main_thread_ms_per_s: +((after.TaskDuration - before.TaskDuration) * 1000 / s).toFixed(1) };
}
try {
  await devtools.send('Performance.enable');
  const release = JSON.parse(fs.readFileSync(path.join(SITE, 'release.json')));
  const args = ['--', '--touch-probe', '--graphics=low', ...ARGS];
  await page.goto(`http://127.0.0.1:${server.address().port}/${release.experiences.play.page}?${args.map(a => 'arg=' + a).join('&')}#${START}`, { waitUntil: 'commit' });
  for (let i = 0; i < 2400 && !await ask(r => window.wfProbe?.said(r), READY[START]); i++) await sleep(25);
  await sleep(14000);
  seen.shown = await watched();
  await ask(() => window.hideTab(true));
  await sleep(4000);
  seen.hidden = await watched();
  await ask(() => window.hideTab(false));
  await sleep(2000);
  seen.back = await ask(() => window.wfProbe.frames.length);
  await sleep(1500);
  seen.goes_on = await ask(() => window.wfProbe.frames.length) > seen.back;
} catch (e) { seen.error = String(e.message).slice(0, 400); }
fs.writeFileSync(option('out'), JSON.stringify(seen, null, 1));
console.log(seen.site, seen.args.join(' '), START, seen.error || '', 'shown', JSON.stringify(seen.shown), 'hidden', JSON.stringify(seen.hidden), 'goes on', seen.goes_on);
await browser.close();
server.close();
