// How fast the helm's clock really runs from a kept moment of the voyage (clock.gd), EMU+SW:
// node clock.mjs --site <dir> --moment <json> --out <json> [--args "..."] [--slow 4] [--watch 12] [--trip <day of the voyage it ends on>, with drawing held]
import { createRequire } from 'node:module';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const option = (name, otherwise) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : otherwise; };
const SITE = path.resolve(option('site')), ARGS = option('args', '').split(' ').filter(Boolean), SLOW = +option('slow', 1), WATCH_S = +option('watch', 12);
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
await context.addInitScript(kept => { try { if (!sessionStorage.wayfarerSession) sessionStorage.wayfarerSession = kept; } catch {} }, fs.readFileSync(option('moment'), 'utf8'));
const page = await context.newPage(), devtools = await context.newCDPSession(page);
const sleep = ms => new Promise(go => setTimeout(go, ms)), ask = (f, given) => page.evaluate(f, given);
const seen = { site: path.basename(SITE), args: ARGS, moment: path.basename(option('moment')), slow: SLOW };
try {
  const release = JSON.parse(fs.readFileSync(path.join(SITE, 'release.json')));
  const args = ['--', '--touch-probe', '--graphics=low', ...ARGS];
  await page.goto(`http://127.0.0.1:${server.address().port}/${release.experiences.play.page}?${args.map(a => 'arg=' + a).join('&')}#helm`, { waitUntil: 'commit' });
  for (let i = 0; i < 2400 && !await ask(() => window.wfProbe?.said('WF_HELM ready') && window.wayfarerTouch?.scene?.met != null); i++) await sleep(25);
  await sleep(3000);
  const start = await ask(() => window.wfProbe.panel('Start'));
  if (start) { await ask(b => { window.wfProbe.tap(b); }, start); await sleep(1500); }
  for (let i = 0; i < 7; i++) {
    const more = await ask(() => window.wfProbe.button('helm.warp_up'));
    if (more) await ask(b => { window.wfProbe.tap(b); }, more);
    await sleep(900);
  }
  const trip = +option('trip', 0);
  if (trip) await ask(() => { window.wfProbe.holdDrawing = true; });
  if (SLOW > 1) { await devtools.send('Emulation.setCPUThrottlingRate', { rate: SLOW }); await sleep(1500); }
  seen.rows = [];
  const began = await ask(() => window.wayfarerTouch.scene.met);
  for (const end = Date.now() + 140000; trip && Date.now() < end; await sleep(250)) {
    const row = await ask(() => { const p = window.wayfarerTouch.scene, up = window.wfProbe.button('helm.warp_up'); if (up && p.warp < 1e6) window.wfProbe.tap(up); return [performance.now(), p.met, p.warp, p.mode]; });
    seen.rows.push(row);
    if (row[1] / 86400 >= trip) break;
  }
  for (let i = 0; i <= WATCH_S && !trip; i++) { seen.rows.push(await ask(() => { const p = window.wayfarerTouch.scene; return [performance.now(), p.met, p.warp, p.mode]; })); await sleep(1000); }
  const [first, last] = [seen.rows[0], seen.rows.at(-1)];
  seen.reached = (last[1] - first[1]) / ((last[0] - first[0]) / 1000);
  const full = seen.rows.slice(1).map((r, i) => [r, seen.rows[i]]).filter(([a, b]) => a[2] >= 1e6 && b[2] >= 1e6).map(([a, b]) => (a[1] - b[1]) / ((a[0] - b[0]) / 1000) / 1e6).sort((a, b) => a - b);
  if (trip) seen.trip = { seconds: +((last[0] - first[0]) / 1000).toFixed(1), from_day: +(began / 86400).toFixed(2), to_day: +(last[1] / 86400).toFixed(2), at_full_clock: full.length, median: full[full.length >> 1], tenth: full[Math.floor(full.length / 10)], least: full[0] };
  seen.frames = await ask(from => window.wfProbe.spread(from), first[0]);
  seen.lines = await ask(() => window.wfProbe.lines.map(l => l[1].slice(0, 160)));
  if (option('shot')) await page.screenshot({ path: option('shot') });
} catch (e) { seen.error = String(e.message).slice(0, 400); }
fs.writeFileSync(option('out'), JSON.stringify(seen, null, 1));
console.log(seen.site, seen.args.join(' '), seen.moment, 'slow', SLOW, seen.error || (seen.trip ? JSON.stringify(seen.trip) + ` gap ${seen.frames.gap.p50} step ${seen.frames.step.p50}/${seen.frames.step.p95}` : '') || `asked ${seen.rows.map(r => Math.round(r[2])).filter((w, i, all) => !i || w !== all[i - 1]).join('>')} reached ${Math.round(seen.reached)} gap ${seen.frames.gap.p50} trip days ${(seen.rows[0][1] / 86400).toFixed(2)}`);
await browser.close();
server.close();
