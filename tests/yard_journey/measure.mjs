// Cost of the Build page on an emulated phone, for one or more built sites under the same conditions, run in turn (#181):
//   node tests/yard_journey/measure.mjs <name>=<built site> [<name>=<built site> ...] [--chrome <binary>] [--rounds 3]
// Requests and bytes for the page as opened and after the ship is asked for, then draw calls, triangles and frame times of the build steps
// and, where the site has it, of the visit to Luna Yard, with what stays in graphics memory after leaving. Bytes are uncompressed file sizes.
// Counts are exact; times come from this machine's renderer and only compare the sites with each other.
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { extname, join, resolve } from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const option = (name, otherwise) => process.argv.includes(name) ? process.argv[process.argv.indexOf(name) + 1] : otherwise;
const sites = process.argv.slice(2).filter(a => /^[\w-]+=/.test(a)).map(a => [a.slice(0, a.indexOf('=')), resolve(a.slice(a.indexOf('=') + 1))]);
const executablePath = option('--chrome'), rounds = Number(option('--rounds', 3)), PREFIX = '/ignition-wayfarer/', PHONE = { width: 390, height: 844 };
const TYPES = { '.js': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.html': 'text/html', '.css': 'text/css' };
const STEPS = ['spine', 'shield', 'last'], SECONDS_INTO_STOP = { surface: 6, terminal: 10, harbor: 12, approach: 6, reveal: 7, berth: 6, fabrication: 21, inspection: 18, installation: 34, airlock: 10 };

const middleOf = values => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)];
function serve(site) {
  const sent = [], server = createServer((request, response) => {
    const path = decodeURIComponent(request.url.split('?')[0]), inside = path.startsWith(PREFIX) ? path.slice(PREFIX.length) : null;
    const file = inside === null ? null : join(site, inside.endsWith('/') || !inside ? `${inside}index.html` : inside);
    if (!file || !existsSync(file) || statSync(file).isDirectory()) return response.writeHead(404).end();
    const body = readFileSync(file);
    sent.push({ path: inside, bytes: body.length });
    response.writeHead(200, { 'content-type': TYPES[extname(file)] ?? 'application/octet-stream', 'cache-control': 'no-store' }).end(body);
  }).listen(0, '127.0.0.1');
  return new Promise(done => server.once('listening', () => done({ server, sent, url: `http://127.0.0.1:${server.address().port}${PREFIX}engineering/build/` })));
}
const total = sent => ({ requests: sent.length, kB: Math.round(sent.reduce((sum, r) => sum + r.bytes, 0) / 1000) });

// Every animation frame is timed until its drawing commands are handed over, and again until the picture is finished.
function timeFrames() {
  const ask = window.requestAnimationFrame.bind(window), pixel = new Uint8Array(4);
  window.frameTimes = [];
  window.requestAnimationFrame = run => ask(now => {
    const from = performance.now();
    run(now);
    const submitted = performance.now(), gl = document.querySelector('#build-view')?.getContext('webgl2');
    gl?.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
    window.frameTimes.push({ submit_ms: submitted - from, frame_ms: performance.now() - from });
  });
}
async function costHere(page) {
  const { times, stats } = await page.evaluate(async rounds => {
    const settled = () => new Promise(done => setTimeout(done, 0));
    const times = [];
    for (let i = 0; i <= rounds; i++) {
      window.frameTimes.length = 0;
      window.dispatchEvent(new Event('resize'));
      while (!window.frameTimes.some(t => t.submit_ms > 0.3)) await settled();
      if (i) times.push(window.frameTimes.find(t => t.submit_ms > 0.3));
    }
    return { times, stats: window.buildSeq.stats() };
  }, rounds);
  return { calls: stats.calls, triangles: stats.triangles, submit_ms: +middleOf(times.map(t => t.submit_ms)).toFixed(1), frame_ms: +middleOf(times.map(t => t.frame_ms)).toFixed(0) };
}

async function measure(browser, site) {
  const { server, sent, url } = await serve(site), context = await browser.newContext({ viewport: PHONE, hasTouch: true, isMobile: true, reducedMotion: 'reduce' }), page = await context.newPage();
  const result = { errors: [] };
  page.on('pageerror', error => result.errors.push(String(error)));
  await page.addInitScript(timeFrames);
  await page.goto(url, { waitUntil: 'networkidle' });
  result.opened = total(sent);
  await page.evaluate(() => window.buildSeq.start());
  await page.waitForFunction(() => window.buildSeq.ready, null, { timeout: 120000 });
  await page.waitForLoadState('networkidle');
  result.withShip = total(sent);
  const ids = await page.$$eval('#steps .step', steps => steps.map(s => s.dataset.step));
  result.steps = {};
  for (const name of STEPS) {
    await page.evaluate(id => window.buildSeq.select(id), name === 'last' ? ids.at(-1) : name);
    result.steps[name] = await costHere(page);
  }
  const { geometries, textures } = await page.evaluate(() => window.buildSeq.stats());
  result.kept = { before: { geometries, textures } };
  if (await page.$('#vscrub')) {
    await page.evaluate(() => document.querySelector('[data-mode=visit]').click());
    await page.waitForFunction(() => window.buildSeq.visit()?.live, null, { timeout: 120000 });
    await page.waitForLoadState('networkidle');
    result.withVisit = total(sent);
    await page.emulateMedia({ reducedMotion: 'no-preference' });
    result.visit = {};
    for (const [stop, seconds] of Object.entries(SECONDS_INTO_STOP)) {
      await page.evaluate(async ([stop, seconds]) => {
        const { advance } = await import('../yard-scene.js'), buttons = [...document.querySelectorAll('#vstops button')], scrub = document.querySelector('#vscrub');
        for (const button of buttons) { button.click(); if (window.buildSeq.visit().stop === stop) break; }
        scrub.value = 1000 * advance(window.buildSeq.visit().progress, seconds);
        scrub.dispatchEvent(new Event('input'));
      }, [stop, seconds]);
      result.visit[stop] = await costHere(page);
    }
    await page.evaluate(() => document.querySelector('#vleave').click());
    await page.waitForFunction(() => !window.buildSeq.visit());
    await costHere(page);
    const after = await page.evaluate(() => window.buildSeq.stats());
    result.kept.after = { geometries: after.geometries, textures: after.textures };
  }
  await context.close();
  server.close();
  return result;
}

const browser = await chromium.launch({ executablePath, args: executablePath ? ['--no-sandbox'] : [] });
try {
  const results = {};
  for (const [name, site] of sites) results[name] = await measure(browser, site);
  console.log(JSON.stringify(results, null, 1));
} finally { await browser.close(); }
