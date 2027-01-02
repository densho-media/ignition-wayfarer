// On demand (needs Playwright): node tests/verify_visit_browser.cjs <built site with the game> <picture folder> [upright|sideways|desktop ...]
// The kept visit (#442) in the built game, on two emulated phone screens and a desktop one: a closed browser, two tabs, a save of an older
// ship, a damaged save, a store without room, and Start anew on the start page and in the game's menu.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const { chromium } = require('playwright');

const [site, pictures, ...asked] = process.argv.slice(2);
const PREFIX = '/ignition-wayfarer/';
const KIND = { '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.html': 'text/html', '.svg': 'image/svg+xml', '.wasm': 'application/wasm' };
const PHONE = { hasTouch: true, isMobile: true, deviceScaleFactor: 1 };
const SCREENS = {
  upright: { viewport: { width: 390, height: 844 }, ...PHONE },
  sideways: { viewport: { width: 844, height: 390 }, ...PHONE },
  desktop: { viewport: { width: 1280, height: 800 } },
};
const STARTS_MS = 240000, ANSWERS_MS = 90000;
const SAME_PLACE_M = 1.5;
const A_DAY_LATER_S = 86400;
const acrossTheRing = ([x, y, z]) => [x, -y, -z];
const apart = (a, b) => Math.hypot(...a.map((x, i) => x - b[i]));
const GAME = JSON.parse(fs.readFileSync(path.join(site, 'play/play.json'))).entry;
const RECORD = 'wayfarerSession';
// A page opened with engine arguments keeps its visit to itself; the menu is pressed by the places of the touch probe, with the visit of the device.
const PROBED = '?arg=--&arg=--touch-probe';
const ONLY_THIS_TAB = 'onlyThisTab: asked.length > 0';

const server = http.createServer((request, response) => {
  const name = decodeURIComponent(request.url.split('?')[0]).slice(PREFIX.length);
  const file = path.join(site, name.endsWith('/') || !name ? `${name}index.html` : name);
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) { response.writeHead(404); response.end(); return; }
  response.writeHead(200, { 'Content-Type': KIND[path.extname(file)] ?? 'application/octet-stream' });
  fs.createReadStream(file).pipe(response);
});

async function onOneScreen(screen, base) {
  const open = [];
  try { return await visitOn(screen, base, open); } catch (error) {
    const page = open.filter(page => !page.isClosed()).at(-1);
    await page?.screenshot({ path: path.join(pictures, `${screen}_failed.png`), timeout: 120000 });
    console.error(screen, 'failed with', await page?.evaluate(() => JSON.stringify([window.wayfarerPlay, window.wayfarerTouch])));
    throw error;
  }
}

async function visitOn(screen, base, open) {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-visit-'));
  const errors = [], passed = [];
  const openBrowser = async () => {
    const browser = await chromium.launchPersistentContext(profile, { ...SCREENS[screen], args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
    await browser.route(/\/play\/[^/]*\?arg=/, async route => {
      const answer = await route.fetch();
      const page = await answer.text();
      assert(page.includes(ONLY_THIS_TAB));
      await route.fulfill({ response: answer, body: page.replace(ONLY_THIS_TAB, 'onlyThisTab: false') });
    });
    browser.on('page', page => open.push(page) && page.on('pageerror', error => errors.push(String(error))));
    return browser;
  };
  const check = (name, ok, detail = '') => { assert(ok, `${screen}: ${name} ${detail}`); passed.push(name); console.log(`${screen}: ok ${name} ${detail}`); };
  const picture = (page, name) => page.screenshot({ path: path.join(pictures, `${screen}_${name}.png`), timeout: 120000 });
  const kept = page => page.evaluate(key => JSON.parse(localStorage.getItem(key)), RECORD);
  const startPage = async browser => {
    const page = await browser.newPage();
    await page.goto(`${base}interior/`);
    await page.waitForFunction(() => !document.getElementById('start').disabled);
    return page;
  };
  const press = (page, selector) => SCREENS[screen].hasTouch ? page.tap(selector) : page.click(selector);
  const plays = async page => {
    await page.waitForFunction(() => window.wayfarerPlay?.state === 'running' && window.wayfarerSession?.perspective, null, { timeout: STARTS_MS });
  };
  const game = async (browser, hash, search = '') => {
    const page = await browser.newPage();
    await page.goto(`${base}play/${GAME}${search}${hash}`);
    await plays(page);
    return page;
  };
  const inTheMenu = async (page, label) => {
    const place = await page.waitForFunction(label => {
      const { panel = [], buttons = [] } = window.wayfarerTouch ?? {};
      const found = panel.find(([text, [x, y]]) => text.startsWith(label) && x + y > 0)?.[1] ?? buttons.find(([, text]) => text === label)?.[2];
      return found && [found[0] + found[2] / 2, found[1] + found[3] / 2];
    }, label, { timeout: ANSWERS_MS });
    await page.waitForTimeout(1500);
    const [x, y] = await page.evaluate(label => {
      const { panel = [], buttons = [] } = window.wayfarerTouch;
      const [left, top, width, height] = panel.find(([text]) => text.startsWith(label))?.[1] ?? buttons.find(([, text]) => text === label)[2];
      return [left + width / 2, top + height / 2];
    }, label);
    await place.dispose();
    await (SCREENS[screen].hasTouch ? page.touchscreen.tap(x, y) : page.mouse.click(x, y));
  };

  let browser = await openBrowser();
  let page = await startPage(browser);
  check('a first visitor sees no kept visit', await page.locator('#kept-visit').isHidden());
  await page.close();
  page = await game(browser, '#interior', PROBED);
  if (SCREENS[screen].hasTouch) await inTheMenu(page, 'Start');
  await page.waitForFunction(() => window.wayfarerTouch.mode === '', null, { timeout: ANSWERS_MS });
  await page.waitForFunction(key => JSON.parse(localStorage.getItem(key))?.clock_s > 6 && Object.keys(JSON.parse(localStorage.getItem(key)).walk ?? {}).length > 0, RECORD, { timeout: ANSWERS_MS });
  const first = await kept(page);
  await page.close();
  const across = { ...first, clock_s: A_DAY_LATER_S, walk: { ...first.walk, at: acrossTheRing(first.walk.at), heading: acrossTheRing(first.walk.heading) } };
  await (page = await startPage(browser)).evaluate(([key, text]) => localStorage.setItem(key, text), [RECORD, JSON.stringify(across)]);
  await page.close();
  page = await game(browser, '#interior');
  await page.waitForFunction(([key, clock]) => JSON.parse(localStorage.getItem(key)).clock_s > clock, [RECORD, A_DAY_LATER_S + 2], { timeout: ANSWERS_MS });
  const before = await kept(page);
  check('the visitor stands on the other side of the ring', apart(before.walk.at, first.walk.at) > 50, `${apart(before.walk.at, first.walk.at).toFixed(1)} m from where a visit begins`);
  check('nothing of the visit is in the tab', await page.evaluate(key => sessionStorage.getItem(key) === null, RECORD));
  await browser.close();

  browser = await openBrowser();
  page = await startPage(browser);
  const words = await page.locator('#kept-visit').innerText();
  check('the start page offers to go on', /continue/i.test(await page.locator('#start').innerText()) && /kept in this browser/.test(words), `"${await page.locator('#start').innerText()}" "${words}"`);
  await page.locator('#kept-visit').scrollIntoViewIfNeeded();
  await picture(page, '1_start_page');
  await press(page, '#start');
  await page.waitForURL(/\/play\//);
  await plays(page);
  await page.waitForFunction(clock => window.wayfarerSession.restored && window.wayfarerSession.clock_s >= clock, before.clock_s, { timeout: ANSWERS_MS });
  const after = await page.evaluate(() => window.wayfarerSession);
  const offM = apart(before.walk.at, after.walk.at);
  check('closed browser: the visit goes on', after.walk.on === before.walk.on && offM < SAME_PLACE_M && after.clock_s < before.clock_s + 300 && after.left_out === '',
    `${before.clock_s.toFixed(1)} s in ${before.walk.on}, then ${after.clock_s.toFixed(1)} s, ${offM.toFixed(2)} m off`);

  const second = await game(browser, '#interior');
  await page.waitForFunction(() => window.wayfarerPlay.state === 'in another tab', null, { timeout: ANSWERS_MS });
  await page.bringToFront();
  await page.waitForTimeout(3000);
  await picture(page, '2_other_tab');
  const written = (await kept(page)).saved_at;
  check('two tabs: the older one stops and says so', /another tab/.test(await page.locator('#detail').innerText()));
  await second.bringToFront();
  await second.waitForFunction(([key, before]) => JSON.parse(localStorage.getItem(key)).saved_at > before, [RECORD, written], { timeout: ANSWERS_MS });
  check('two tabs: the newer one keeps the visit', await second.evaluate(() => window.wayfarerPlay.state === 'running'));
  await page.bringToFront();
  await press(page, '#retry');
  await plays(page);
  check('two tabs: Go on here takes it back', await second.evaluate(() => window.wayfarerPlay.state === 'in another tab') && (await page.evaluate(() => window.wayfarerSession.restored)));
  await second.close();
  const whole = await kept(page);
  await page.close();

  const withTheRecord = async text => {
    const page = await startPage(browser);
    await page.evaluate(([key, text]) => localStorage.setItem(key, text), [RECORD, text]);
    await page.close();
  };
  await withTheRecord(JSON.stringify({ ...whole, clock_s: 90061, walk: { on: 'RAIL' }, habitat: { ...whole.habitat, atlas: 3 } }));
  page = await game(browser, '#interior');
  await page.waitForSelector('#tell:not([hidden])', { timeout: ANSWERS_MS });
  await picture(page, '3_older_save');
  const told = await page.locator('#told').innerText();
  check('older save: what is lost is named, the rest goes on', /your place inside/.test(told) && /the Atlas/.test(told) && await page.evaluate(() => window.wayfarerSession.clock_s >= 90061), `"${told}"`);
  await press(page, '#tell button');
  check('older save: one press and the game goes on', await page.locator('#tell').isHidden());
  await page.close();

  await withTheRecord(JSON.stringify(whole).slice(0, 400));
  page = await startPage(browser);
  check('damaged save: the start page says so', /cannot be read/.test(await page.locator('#kept-visit').innerText()));
  await picture(page, '4_damaged_save');
  await page.close();
  page = await game(browser, '#interior');
  await page.waitForSelector('#tell:not([hidden])', { timeout: ANSWERS_MS });
  check('damaged save: a new visit begins', /could not be read/.test(await page.locator('#told').innerText()) && await page.evaluate(() => !window.wayfarerSession.restored));
  await page.waitForFunction(key => { try { return JSON.parse(localStorage.getItem(key)).schema === 1; } catch (e) { return false; } }, RECORD, { timeout: ANSWERS_MS });
  await page.close();

  page = await startPage(browser);
  await page.evaluate(key => {
    localStorage.removeItem(key);
    let size = 1 << 20;
    for (let i = 0; size >= 1; i++) { try { localStorage.setItem('filling' + i, 'x'.repeat(size)); } catch (e) { size >>= 1; } }
  }, RECORD);
  await page.close();
  page = await game(browser, '#interior');
  await page.waitForSelector('#tell:not([hidden])', { timeout: ANSWERS_MS });
  await picture(page, '5_full_store');
  check('full store: the game says the visit lasts as long as the tab', /no room/.test(await page.locator('#told').innerText()));
  await press(page, '#tell button');
  await page.waitForFunction(key => sessionStorage.getItem(key), RECORD, { timeout: ANSWERS_MS });
  const inTheTab = await page.evaluate(key => JSON.parse(sessionStorage.getItem(key)).clock_s, RECORD);
  await page.reload();
  await plays(page);
  check('full store: a reload goes on from the tab', await page.evaluate(clock => window.wayfarerSession.restored && window.wayfarerSession.clock_s >= clock, inTheTab));
  await page.evaluate(() => Object.keys(localStorage).filter(key => key.startsWith('filling')).forEach(key => localStorage.removeItem(key)));
  await page.close();

  await withTheRecord(JSON.stringify({ ...whole, clock_s: 90061 }));
  page = await game(browser, '#interior', PROBED);
  if (SCREENS[screen].hasTouch) {
    await inTheMenu(page, 'Menu');
    await inTheMenu(page, 'Settings');
  } else await page.keyboard.press('Home', { delay: 1000 });
  await page.waitForFunction(() => window.wayfarerTouch.panel.some(([text]) => text.startsWith('Your visit')), null, { timeout: ANSWERS_MS });
  await page.waitForTimeout(1500);
  await picture(page, '6_way_to_the_visit');
  await inTheMenu(page, 'Your visit');
  await page.waitForTimeout(1500);
  await picture(page, '7_your_visit');
  await inTheMenu(page, 'Start anew');
  await page.waitForTimeout(1500);
  await picture(page, '8_start_anew');
  await inTheMenu(page, 'Yes, start anew');
  await page.waitForFunction(() => window.wayfarerSession.clock_s < 1000, null, { timeout: ANSWERS_MS });
  await page.waitForFunction(key => JSON.parse(localStorage.getItem(key)).clock_s < 1000, RECORD, { timeout: ANSWERS_MS });
  check('menu: a new visit begins', true);
  await page.waitForTimeout(3000);
  await picture(page, '9_begun_anew');
  await page.close();

  page = await startPage(browser);
  await press(page, '#start-anew');
  await picture(page, '10_start_page_asks');
  await press(page, '#kept-visit .sure button >> nth=0');
  await page.waitForLoadState();
  await page.waitForFunction(() => document.getElementById('kept-visit')?.hidden);
  check('start page: a new visit begins', await page.evaluate(key => localStorage.getItem(key) === null && !/continue/i.test(document.getElementById('start').innerText), RECORD));
  check('no page error', errors.length === 0, errors.join(' | '));
  await browser.close();
  return passed.length;
}

server.listen(0, '127.0.0.1', async () => {
  fs.mkdirSync(pictures, { recursive: true });
  const base = `http://127.0.0.1:${server.address().port}${PREFIX}`;
  const results = await Promise.allSettled((asked.length ? asked : Object.keys(SCREENS)).map(screen => onOneScreen(screen, base)));
  for (const { reason } of results) if (reason) console.error(reason.message);
  server.close();
  process.exit(results.some(({ reason }) => reason) ? 1 : 0);
});
