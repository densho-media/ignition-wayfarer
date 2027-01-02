// On demand (needs Playwright): node tests/verify_trainee_route_browser.cjs <built site or wos.py preview with three.js> [picture folder] [axe.min.js]
// The trainee's way from the Moon to the start page of the walk, on an emulated phone, from stop to stop with no file of the game loaded:
// join, ride, skip, reload, browser Back, hand over to the ship, an inspection under way in the ship session, the ship flying free, the habitats and three experiments
// beside the shift, leave, and a visitor who never joins.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { chromium } = require('playwright');

const [site, pictures, axeFile] = process.argv.slice(2);
const PREFIX = '/ignition-wayfarer/';
const PHONE = { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 };
const KIND = { '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.html': 'text/html', '.svg': 'image/svg+xml', '.wasm': 'application/wasm' };
const HEAVY = /\/play\/.*\.(wasm|pck)$/;
const PLAY = { entry: 'index.html', bytes: { engine: 40e6 }, loads: { interior: ['a.wasm'], exterior: ['a.wasm'], helm: ['a.wasm'] } };

const server = http.createServer((request, response) => {
  const name = decodeURIComponent(request.url.split('?')[0]).slice(PREFIX.length);
  const file = path.join(site, name.endsWith('/') || !name ? `${name}index.html` : name);
  if (name === 'play/play.json' && !fs.existsSync(file)) { response.writeHead(200, { 'Content-Type': KIND['.json'] }); response.end(JSON.stringify(PLAY)); return; }
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) { response.writeHead(404); response.end(); return; }
  response.writeHead(200, { 'Content-Type': KIND[path.extname(file)] ?? 'application/octet-stream' });
  response.end(fs.readFileSync(file));
});

server.listen(0, '127.0.0.1', async () => {
  const base = `http://127.0.0.1:${server.address().port}${PREFIX}`;
  const open = async options => {
    const browser = await chromium.launch(options), context = await browser.newContext(PHONE), page = await context.newPage(), heavy = [], errors = [];
    page.on('request', r => HEAVY.test(new URL(r.url()).pathname) && heavy.push(r.url()));
    page.on('pageerror', e => errors.push(String(e)));
    return { browser, context, page, heavy, errors };
  };
  const stored = page => page.evaluate(() => JSON.parse(localStorage.getItem('wayfarer-trainee')));
  const stop = page => page.evaluate(() => window.buildSeq.visit()?.stop);
  const visitReady = page => page.waitForFunction(() => window.buildSeq?.visit() && document.querySelector('.mentor-ask'));
  const press = (page, name) => page.getByRole('button', { name, exact: true }).first().tap();
  const visitYard = async page => { await page.evaluate(() => document.querySelector('#q').dataset.mode === 'steps' && document.querySelector('#q-lab').click()); await press(page, 'Visit Luna Yard'); };
  const more = page => page.evaluate(() => { document.querySelector('#vmore').open = true; });
  async function look(page, name) {
    const [wide, screen] = await page.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
    assert.ok(wide <= screen, `${name}: wider than the screen`);
    assert.deepEqual(await page.$$eval('.route button, .route a, .route summary', all => all.filter(e => e.offsetParent && e.getBoundingClientRect().height < 43.5).map(e => e.textContent)), [], `${name}: small targets`);
    if (axeFile) {
      await page.addScriptTag({ path: axeFile });
      const found = await page.evaluate(async () => (await axe.run('.route', { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] })).violations.map(v => `${v.id}: ${v.nodes[0].html}`));
      assert.deepEqual(found, [], name);
    }
    if (pictures) { await page.locator('.route').first().scrollIntoViewIfNeeded(); await page.screenshot({ path: path.join(pictures, `${name}.png`) }); }
  }

  const { browser, context, page, heavy, errors } = await open();
  try {
    await page.goto(`${base}engineering/build/`);
    await page.waitForFunction(() => window.buildSeq);
    await visitYard(page); await visitReady(page);
    assert.equal(await stop(page), 'surface');
    assert.equal(await stored(page), null);
    await look(page, '1_welcome');
    await more(page); await press(page, 'Join as a trainee');
    assert.equal((await stored(page)).at, 'luna');
    await look(page, '2_joined');
    console.log('PASS the welcome stores nothing until the visitor joins');

    await press(page, 'Next');
    assert.deepEqual([await stop(page), (await stored(page)).at, (await stored(page)).outcomes], ['lift', 'lift', { luna: 'done' }]);
    await more(page); await press(page, 'Skip this part');
    assert.deepEqual([await stop(page), (await stored(page)).at, (await stored(page)).outcomes.lift], ['terminal', 'harbor', 'skipped']);
    await more(page); await press(page, 'Leave the visit'); await page.waitForFunction(() => !window.buildSeq.visit());
    await visitYard(page); await visitReady(page);
    await more(page); await press(page, 'Skip this part');
    assert.deepEqual([(await stored(page)).at, await page.locator('.mentor-ask').count()], ['yard', 1]);
    await page.locator('#vstops button').nth(3).evaluate(b => b.click());
    await more(page); await press(page, '▶ Play');
    await press(page, 'Ask the engineer');
    assert.equal(await page.evaluate(() => window.buildSeq.visit().playing), false);
    assert.equal(await page.locator('.mentor h2').textContent(), 'Weightless, but still heavy to stop');
    if (pictures) await page.screenshot({ path: path.join(pictures, '3_engineer.png') });
    console.log('PASS riding, skipping and the engineer follow the visit, and a question pauses it');

    await page.locator('#vstops button').nth(10).evaluate(b => b.click());
    assert.equal(await stop(page), 'inspection');
    await page.reload(); await visitReady(page);
    assert.equal(await stop(page), 'inspection');
    const second = await context.newPage();
    await second.goto(`${base}engineering/build/`); await second.waitForFunction(() => window.buildSeq);
    await visitYard(second); await visitReady(second);
    assert.equal(await stop(second), 'inspection');
    await second.close();
    console.log('PASS a reload and a new visit go on where the trainee left');

    await page.locator('#vstops button').last().evaluate(b => b.click());
    assert.deepEqual([await stop(page), (await stored(page)).at, (await stored(page)).outcomes.yard, (await stored(page)).yard], ['airlock', 'inspection', 'done', { fixture: 25, scan: 'pass' }]);
    await look(page, '4_airlock');
    await page.locator('#vscan a.button').tap();
    await page.waitForURL(`${base}interior/`); await page.waitForSelector('#route .route-at');
    const forward = () => page.$eval('#start', b => b.dataset.goOn ?? '');
    assert.equal(await forward(), '#interior-shift');
    assert.deepEqual(heavy, []);
    await look(page, '5_aboard');
    await page.goBack(); await visitReady(page);
    assert.equal(await stop(page), 'airlock');
    await page.goForward(); await page.waitForSelector('#route .route-at');
    console.log('PASS the airlock leads to the first shift aboard, Back returns to it, and nothing heavy was loaded');

    const aboard = session => page.evaluate(session => localStorage.setItem('wayfarerSession', JSON.stringify({ schema: 1, ...session })), session);
    const steps = done => ({ inspection: { steps: Object.fromEntries(done.map(s => [s, 1])) } }), inspect = done => aboard(steps(done));
    await inspect(['select', 'suit', 'exit', 'handrail', 'handoff']);
    await page.reload(); await page.waitForSelector('#route .route-at');
    assert.match(await page.locator('#route').textContent(), /5 of 9 steps are done\. Next: observe the component/);
    assert.equal((await stored(page)).stops.inspection, 'handoff');
    await look(page, '6_resumed');
    await aboard({ ...steps(['select', 'suit', 'exit']), perspective: 'exterior' });
    await page.reload(); await page.waitForSelector('#route .route-at');
    assert.equal(await page.getByRole('link', { name: 'Go there' }).getAttribute('href'), '../exterior/');
    await page.evaluate(() => localStorage.removeItem('wayfarerSession'));
    await page.reload(); await page.waitForSelector('#route .route-at');
    assert.match(await page.locator('#route').textContent(), /no longer kept here/);
    await inspect(['select', 'suit', 'exit', 'handrail', 'handoff', 'observe', 'return', 'recover', 'reenter']);
    await page.reload(); await page.waitForSelector('#route .route-at');
    assert.deepEqual([(await stored(page)).at, (await stored(page)).outcomes.inspection, await page.locator('#route a').first().getAttribute('href')], ['flight', 'done', '../helm/']);
    await page.locator('#route summary').tap(); await press(page, 'The habitats');
    assert.deepEqual([(await stored(page)).at, await forward()], ['habitats', '']);
    await page.goto(`${base}exterior/`); await page.waitForSelector('#route .route-at');
    assert.equal(await page.locator('#route a').first().getAttribute('href'), '../interior/');
    await page.evaluate(() => localStorage.removeItem('wayfarerSession'));

    const places = await page.evaluate(async () => (await import('../play/trainee-state.js')).CHECKPOINTS.find(c => c.id === 'habitats').stops);
    const toured = stops => ({ perspective: 'interior', walk: { on: 'RING_B' }, habitat: { tour: { done: Object.fromEntries(stops.map(s => [s, 1])) } } });
    await page.goto(`${base}interior/`); await aboard(toured(places.slice(0, 3)));
    await page.reload(); await page.waitForSelector('#route .route-at');
    assert.match(await page.locator('#route').textContent(), /3 of 8 places/);
    await look(page, '7_habitats');
    await aboard(toured(places));
    await page.reload(); await page.waitForSelector('#route .route-at');
    assert.deepEqual([(await stored(page)).at, (await stored(page)).outcomes.habitats], ['flight', 'done']);
    await page.locator('#route summary').tap(); await press(page, 'The experiments');
    assert.equal(await page.locator('.route-try a').count(), 3);
    await look(page, '8_experiments');
    await page.getByRole('link', { name: 'Why is a tiny grain so dangerous?' }).tap();
    for (const [slug, next] of [['dust', 'Where does the heat go?'], ['fusion', 'What is inside one engine?'], ['fiji-drive', null]]) {
      await page.waitForURL(`**/engineering/${slug}/`); await page.waitForSelector('#trainee-route .route-at'); await page.waitForSelector('.mentor-ask');
      assert.equal((await stored(page)).stops.experiments, slug);
      assert.equal(await page.getByRole('link', { name: 'Back aboard' }).getAttribute('href'), '../../interior/');
      assert.equal(await page.locator('.wos-journey').isVisible(), false);
      await look(page, `9_${slug}`);
      if (next) await page.getByRole('link', { name: `Next: ${next}` }).tap();
    }
    await press(page, 'Back to your shift');
    await page.waitForURL(`${base}helm/`); await page.waitForSelector('#route .route-at');
    assert.deepEqual([(await stored(page)).at, (await stored(page)).outcomes.experiments, new URL(page.url()).pathname.endsWith('/helm/')], ['flight', 'done', true]);
    await look(page, '10_flight');
    await aboard({ perspective: 'helm', flight_kind: 'voyage', flight: { texts: { phase: 'CLEAR' } } });
    await page.reload(); await page.waitForSelector('#route .route-at');
    assert.equal((await stored(page)).outcomes.flight, 'done');
    assert.match(await page.locator('#route').textContent(), /First shift complete/);
    await look(page, '11_end');
    assert.deepEqual(heavy, []);
    console.log('PASS the habitats and three experiments stand beside the shift and lead back, and the ship flying free ends it');

    await press(page, 'Leave the route');
    await page.goto(`${base}exterior/`); await page.waitForSelector('#route .route-at');
    assert.match(await page.locator('#route').textContent(), /keeps your place: at the helm/);
    await page.goto(`${base}engineering/burn/`); await page.waitForSelector('#ship-place');
    assert.equal(await page.getByRole('link', { name: 'Back aboard' }).getAttribute('href'), '../../helm/');
    await page.evaluate(() => localStorage.removeItem('wayfarerSession'));
    await page.goto(`${base}exterior/`); await page.waitForLoadState('networkidle');
    assert.equal(await page.locator('#route').isVisible(), false);
    await page.goto(`${base}engineering/fusion/`); await page.waitForLoadState('networkidle');
    assert.deepEqual([await page.locator('#trainee-route').isVisible(), await page.locator('.wos-journey').isVisible()], [false, true]);
    console.log('PASS a visitor without the route is led back to the ship they left, and sees nothing when there is none');
    console.log('PASS an open inspection is taken up again, a finished one moves the route on, and leaving clears the start pages');
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }

  const blind = await open({ args: ['--disable-gpu', '--disable-3d-apis'] });
  try {
    await blind.page.goto(`${base}engineering/build/#visit-surface`); await visitReady(blind.page);
    await press(blind.page, 'Visit Luna Yard in 3D');
    await blind.page.waitForFunction(() => document.querySelector('#cstatus').textContent.includes('WebGL'));
    await more(blind.page); await press(blind.page, 'Join as a trainee');
    for (let i = 0; i < 40 && await stop(blind.page) !== 'airlock'; i++) await press(blind.page, 'Next');
    assert.equal((await stored(blind.page)).at, 'inspection');
    await blind.page.locator('#vscan a.button').tap(); await blind.page.waitForSelector('#route .route-at');
    assert.equal(await blind.page.locator('#route li').count(), 9);
    assert.equal(await blind.page.locator('#start').isDisabled(), true);
    await look(blind.page, '12_no_webgl');
    await press(blind.page, 'Skip this part'); await blind.page.locator('#route summary').tap(); await press(blind.page, 'The experiments');
    await blind.page.getByRole('link', { name: 'Why is a tiny grain so dangerous?' }).tap();
    await blind.page.waitForURL('**/engineering/dust/');
    assert.deepEqual(blind.errors, []);
    console.log('PASS without WebGL the captions carry the whole way, and the route can go past the walk');
  } finally { await blind.browser.close(); server.close(); }
});
