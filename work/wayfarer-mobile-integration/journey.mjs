import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');

const USAGE = 'node journey.mjs --base <site root URL served like Pages> --out <dir>';
const arg = (name) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : undefined; };
const BASE = arg('base');
const OUT = arg('out');
if (!BASE || !OUT) { console.error(USAGE); process.exit(2); }
fs.mkdirSync(path.join(OUT, 'shots'), { recursive: true });

const PROFILES = {
  'narrow-portrait': { viewport: { width: 320, height: 568 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
  'phone-portrait': { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
  'phone-landscape': { viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1366, height: 768 }, deviceScaleFactor: 1, isMobile: false, hasTouch: false },
};
const ENGINE_FILES = [/\/play\/.*\.wasm$/, /\.pck$/, /\/play\/engine-[^/]*\.js$/];
const MODEL_FILES = [/\.glb$/, /\/vendor\/three\//];
const DIRECT = ['', 'explore/', 'viewer/', 'interior/', 'exterior/', 'simulations/', 'engineering/', 'status/', 'status/benchmark/',
  'engineering/dust/', 'engineering/fusion-ignition/', 'engineering/burn/', 'engineering/build/', 'engineering/compare/',
  'engineering/breakthrough-lab/', 'engineering/baseline/', 'engineering/weakest-links/'];
const LEGACY = [['play/', /\/play\/$/], ['play/#eva', /\/exterior\/$/], ['play/#exterior', /\/exterior\/$/],
  ['play/#interior', /\/(play|interior)\/(#interior)?$/], ['simulations/', /\/simulations\/$/], ['engineering/#problems', /\/engineering\/#problems$/],
  ['status/#advisories', /\/status\/#advisories$/], ['viewer/#view=side', /\/viewer\/#view=side$/]];
const WEBGL_OFF = 'const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, ...o) { return /webgl/.test(k) ? null : g.call(this, k, ...o); };';

const checks = [];
const record = (name, ok, detail = {}) => { checks.push({ name, ok: !!ok, ...detail }); console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${Object.keys(detail).length ? ' ' + JSON.stringify(detail).slice(0, 220) : ''}`); };
const rel = (url) => url.slice(BASE.length);
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });

async function context(profile, extra = {}) {
  const ctx = await browser.newContext({ ...PROFILES[profile], serviceWorkers: 'block', ...extra });
  const page = await ctx.newPage();
  const requests = [];
  const errors = [];
  page.on('request', (r) => requests.push(r.url()));
  page.on('pageerror', (e) => errors.push(String(e).slice(0, 200)));
  page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text().slice(0, 200)); });
  return { ctx, page, requests, errors };
}

const shot = (page, name) => page.screenshot({ path: path.join(OUT, 'shots', `${name}.png`), timeout: 30000 }).catch(() => {});
const overflowX = (page) => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
const title = (page) => page.evaluate(() => document.querySelector('.wos-title')?.textContent ?? '');
const settle = (page, ms = 1200) => page.waitForTimeout(ms);
const tapOrClick = (page, profile, locator) => (PROFILES[profile].hasTouch ? locator.tap() : locator.click());
const loaded = (requests, patterns) => requests.filter((u) => patterns.some((p) => p.test(u))).map(rel);

async function journey(profile) {
  const { ctx, page, requests, errors } = await context(profile);
  const steps = [];
  const at = async (name) => { await settle(page); steps.push({ name, url: rel(page.url()), title: await title(page), overflow_x: await overflowX(page) }); await shot(page, `${profile}--${steps.length}-${name}`); };
  await page.goto(BASE, { waitUntil: 'load' });
  await at('discover');
  record(`${profile}: Discover opens with no engine or model`, !loaded(requests, [...ENGINE_FILES, ...MODEL_FILES]).length, { loaded: loaded(requests, [...ENGINE_FILES, ...MODEL_FILES]) });
  await tapOrClick(page, profile, page.locator('#go-explore'));
  await page.waitForURL(/\/explore\/$/);
  await page.waitForFunction(() => window.wayfarerExplore?.camera, null, { timeout: 240000 }).catch(() => {});
  await at('ship');
  record(`${profile}: Explore the ship opens First look without Godot`, /explore\/$/.test(page.url()) && !loaded(requests, ENGINE_FILES).length);
  await tapOrClick(page, profile, page.locator('#go-walk'));
  await page.waitForURL(/\/interior\/$/);
  await at('habitat');
  record(`${profile}: Inside opens the habitat launcher, no engine before Start`, (await page.locator('#start').count()) === 1 && !loaded(requests, ENGINE_FILES).length, { title: steps.at(-1).title });
  await tapOrClick(page, profile, page.locator('.wos-nav a[href$="simulations/"]'));
  await page.waitForURL(/\/simulations\/$/);
  await at('science');
  record(`${profile}: the bar's Science opens the questions, titled Science`, steps.at(-1).title === 'Science', { title: steps.at(-1).title });
  const evidence = page.locator('details.sq-ev').first();
  await evidence.locator('summary').scrollIntoViewIfNeeded();
  await tapOrClick(page, profile, evidence.locator('summary'));
  const record0 = evidence.locator('li a').first();
  record(`${profile}: Evidence and limits opens with marks`, await evidence.evaluate((d) => d.open && d.querySelectorAll('.ev').length > 0));
  await at('evidence');
  const target = await record0.getAttribute('href');
  await tapOrClick(page, profile, record0);
  await page.waitForLoadState('load');
  await at('record');
  record(`${profile}: an evidence link opens its record`, !/simulations\/$/.test(page.url()), { href: target, url: rel(page.url()) });
  const back = [];
  for (let i = 0; i < 5; i += 1) {
    await page.goBack({ waitUntil: 'load' }).catch(() => {});
    await settle(page, 600);
    back.push(rel(page.url()));
  }
  record(`${profile}: Back walks the path home`, back.at(-1) === '' && back.includes('simulations/') && back.includes('interior/') && back.includes('explore/'), { back });
  await shot(page, `${profile}--back-home`);
  record(`${profile}: no page in the journey scrolls sideways`, steps.every((s) => s.overflow_x <= 0), { steps: steps.map((s) => `${s.name}:${s.overflow_x}`) });
  record(`${profile}: no script error on the journey`, !errors.length, { errors });
  await ctx.close();
  return steps;
}

async function directEntry(profile) {
  const { ctx, page, requests, errors } = await context(profile);
  const rows = [];
  for (const p of DIRECT) {
    requests.length = 0; errors.length = 0;
    const response = await page.goto(BASE + p, { waitUntil: 'load', timeout: 60000 }).catch((e) => ({ status: () => String(e).slice(0, 80) }));
    await settle(page, 800);
    rows.push({ page: p, status: response.status(), title: await title(page), overflow_x: await overflowX(page),
      engine: loaded(requests, ENGINE_FILES).length, errors: errors.slice(0, 3) });
  }
  const bad = rows.filter((r) => r.status !== 200 || r.overflow_x > 0 || r.engine || r.errors.length);
  record(`${profile}: direct entry to ${DIRECT.length} pages answers, fits and loads no engine`, !bad.length, { bad });
  await ctx.close();
  return rows;
}

async function legacy() {
  const { ctx, page } = await context('phone-portrait');
  const rows = [];
  for (const [from, expect] of LEGACY) {
    await page.goto('about:blank');
    await page.goto(BASE + from, { waitUntil: 'load' });
    await settle(page, 800);
    rows.push({ from, to: rel(page.url()), ok: expect.test(page.url()) });
  }
  record('legacy links land where they did', rows.every((r) => r.ok), { rows });
  await page.goto(BASE + 'status/', { waitUntil: 'load' });
  const letters = {};
  for (const [k, want] of [['s', 'explore/'], ['r', 'engineering/'], ['a', 'explore/'], ['y', 'status/'], ['m', 'simulations/'], ['o', '']]) {
    await page.goto(BASE + 'engineering/baseline/', { waitUntil: 'load' });
    await page.keyboard.press('g'); await page.keyboard.press(k);
    await page.waitForLoadState('load'); await settle(page, 500);
    letters[k] = rel(page.url()) === want;
  }
  record('earlier shortcut letters still go home to their pages', Object.values(letters).every(Boolean), { letters });
  await ctx.close();
}

async function staticFallback() {
  const noJs = await context('phone-portrait', { javaScriptEnabled: false });
  const rows = [];
  for (const p of ['', 'simulations/', 'status/', 'engineering/', 'explore/', 'interior/']) {
    await noJs.page.goto(BASE + p, { waitUntil: 'load' });
    rows.push({ page: p, nav: await noJs.page.locator('.wos-nav a').count(), text: (await noJs.page.locator('main, #wos-work').first().innerText().catch(() => '')).length,
      overflow_x: await overflowX(noJs.page) });
  }
  await shot(noJs.page, 'no-js--interior');
  await noJs.page.goto(BASE, { waitUntil: 'load' });
  await shot(noJs.page, 'no-js--discover');
  record('without JavaScript every page keeps its three destinations, text and fit', rows.every((r) => r.nav === 3 && r.text > 80 && r.overflow_x <= 0), { rows });
  await noJs.ctx.close();
  const noGl = await context('phone-portrait');
  await noGl.page.addInitScript(WEBGL_OFF);
  await noGl.page.goto(BASE + 'explore/', { waitUntil: 'load' });
  await settle(noGl.page, 2500);
  const state = await noGl.page.evaluate(() => ({ still: !!document.querySelector('.explore-still img'), links: ['go-walk', 'go-outside', 'go-full'].filter((id) => document.getElementById(id)).length }));
  await shot(noGl.page, 'no-webgl--explore');
  record('without WebGL First look shows the picture and every way on', state.still && state.links === 3, state);
  await noGl.ctx.close();
}

async function inputAndMotion() {
  const kb = await context('phone-portrait');
  const desk = await context('desktop');
  await desk.page.goto(BASE, { waitUntil: 'load' });
  const order = [];
  for (let i = 0; i < 14; i += 1) {
    await desk.page.keyboard.press('Tab');
    order.push(await desk.page.evaluate(() => { const a = document.activeElement; const s = getComputedStyle(a); return { id: a.id || a.className || a.tagName, text: (a.innerText || a.getAttribute('aria-label') || '').trim().slice(0, 24), outline: s.outlineStyle !== 'none' || s.boxShadow !== 'none' }; }));
  }
  await desk.ctx.close();
  record('keyboard: Tab reaches Explore the ship early with a visible focus ring', order.findIndex((o) => o.id === 'go-explore') >= 0 && order.findIndex((o) => o.id === 'go-explore') < 8 && order.filter((o) => o.id === 'go-explore').every((o) => o.outline), { order: order.map((o) => `${o.id}${o.outline ? '' : '(no ring)'}`) });
  await kb.page.goto(BASE + 'simulations/', { waitUntil: 'load' });
  await kb.page.locator('details.wos-secs > summary').focus();
  await kb.page.keyboard.press('Enter');
  const opened = await kb.page.evaluate(() => document.querySelector('details.wos-secs').open);
  await kb.page.keyboard.press('Escape');
  await settle(kb.page, 300);
  const closed = await kb.page.evaluate(() => !document.querySelector('details.wos-secs').open);
  record('keyboard (phone layout): Enter opens the sections sheet and Escape closes it', opened && closed);
  await kb.ctx.close();

  const touch = await context('phone-portrait');
  await touch.page.goto(BASE + 'simulations/', { waitUntil: 'load' });
  await touch.page.locator('details.wos-secs > summary').tap();
  const sheetOpen = await touch.page.evaluate(() => document.querySelector('details.wos-secs').open);
  await shot(touch.page, 'phone-portrait--sections-sheet');
  await touch.page.goBack(); await settle(touch.page, 400);
  record('touch: the sections sheet opens by tap and browser Back closes it on the same page', sheetOpen && await touch.page.evaluate(() => !document.querySelector('details.wos-secs').open) && /simulations\/$/.test(touch.page.url()));
  const small = await touch.page.evaluate(() => [...document.querySelectorAll('.wos-nav a, .wos-bar summary, .wos-bar .mark, a.button, .sq-ev > summary')]
    .filter((e) => e.checkVisibility()).map((e) => e.getBoundingClientRect()).filter((r) => r.width < 44 || r.height < 44).length);
  record('touch: shell and primary targets are at least 44 px', small === 0, { under_44: small });
  await touch.ctx.close();

  const calm = await context('phone-portrait', { reducedMotion: 'reduce' });
  const motion = {};
  for (const p of ['', 'simulations/', 'explore/']) {
    await calm.page.goto(BASE + p, { waitUntil: 'load' });
    await settle(calm.page, 1500);
    motion[p || 'discover'] = await calm.page.evaluate(() => ({ dur: getComputedStyle(document.documentElement).getPropertyValue('--dur').trim(),
      running: document.getAnimations().filter((a) => a.playState === 'running' && (a.effect?.getTiming().duration ?? 0) > 0).length,
      smooth: getComputedStyle(document.documentElement).scrollBehavior }));
  }
  record('reduced motion: no running CSS animation or smooth scroll on Discover, Science and First look', Object.values(motion).every((m) => !m.running && m.smooth !== 'smooth'), { motion });
  await calm.ctx.close();
}

const journeys = {};
for (const profile of Object.keys(PROFILES)) journeys[profile] = await journey(profile);
const direct = {};
for (const profile of ['narrow-portrait', 'phone-landscape']) direct[profile] = await directEntry(profile);
await legacy();
await staticFallback();
await inputAndMotion();
const version = browser.version();
await browser.close();
fs.writeFileSync(path.join(OUT, 'journey.json'), JSON.stringify({ evidence_class: 'EMU', browser: version, base: BASE,
  profiles: PROFILES, passed: checks.filter((c) => c.ok).length, failed: checks.filter((c) => !c.ok).length, checks, journeys, direct }, null, 1) + '\n');
console.log(`${checks.filter((c) => c.ok).length}/${checks.length} PASS -> ${path.join(OUT, 'journey.json')}`);
process.exit(checks.every((c) => c.ok) ? 0 : 1);
