// On demand (needs Playwright): node tests/verify_mentor_browser.cjs [picture folder] [axe.min.js]. The systems engineer's panel in a real
// browser at phone and desktop size: it stays shut until asked, works by keyboard and by touch, every lesson can be skipped, its text
// fits, and its links lead to the site's places. With axe-core it also runs the WCAG 2.1 A and AA rules on every lesson.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { chromium } = require('playwright');

const WEB = path.join(__dirname, '../web');
const [pictures, axeFile] = process.argv.slice(2);
const KIND = { '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css' };
const PAGE = `<!doctype html><html lang="en"><head><title>Engineer check</title><meta name="viewport" content="width=device-width">
<link rel="stylesheet" href="/site.css"><link rel="stylesheet" href="/play/mentor.css"></head><body><main style="padding:16px"><h1>Check</h1><div id="mentor"></div></main>
<script type="module">import { openMentor } from '/play/mentor.js'; import { CHECKPOINTS } from '/play/trainee-state.js';
window.left = []; window.checkpoints = CHECKPOINTS.map(c => c.id);
window.mentor = await openMentor(document.querySelector('#mentor'), { siteRoot: '/', checkpoint: 'habitats', stop: 'TUBE_A', onOutcome: o => left.push(o) });</script></body></html>`;

const server = http.createServer((request, response) => {
  const file = path.join(WEB, new URL(request.url, 'http://site').pathname);
  const isFile = file.startsWith(WEB) && fs.existsSync(file) && fs.statSync(file).isFile();
  response.writeHead(200, { 'Content-Type': isFile ? KIND[path.extname(file)] ?? 'application/octet-stream' : 'text/html' });
  response.end(isFile ? fs.readFileSync(file) : PAGE);
});

async function checkLesson(page, name, size) {
  const width = await page.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
  assert.ok(width[0] <= width[1], `${name} ${size}: wider than the screen`);
  const small = await page.$$eval('.mentor button, .mentor input, .mentor summary, .mentor-ship a', all => all.filter(e => e.offsetParent && e.getBoundingClientRect().height < 43.5).map(e => e.textContent));
  assert.deepEqual(small, [], `${name} ${size}: small targets`);
  if (!axeFile) return;
  await page.evaluate(() => document.querySelectorAll('.mentor details').forEach(d => { d.open = true; }));
  const violations = await page.evaluate(async () => (await axe.run('#mentor', { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] })).violations.map(v => `${v.id}: ${v.nodes[0].html}`));
  assert.deepEqual(violations, [], `${name} ${size}`);
}

server.listen(0, '127.0.0.1', async () => {
  const site = `http://127.0.0.1:${server.address().port}/`;
  const browser = await chromium.launch();
  try {
    for (const [size, options] of Object.entries({ phone: { viewport: { width: 360, height: 740 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 },
      desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 } })) {
      const page = await (await browser.newContext(options)).newPage();
      const errors = [];
      page.on('pageerror', e => errors.push(String(e)));
      page.on('console', m => m.type() === 'error' && errors.push(m.text()));
      await page.goto(site);
      await page.waitForFunction(() => window.mentor);
      if (axeFile) await page.addScriptTag({ path: axeFile });
      const ask = page.getByRole('button', { name: 'Ask the engineer' });
      assert.equal(await page.locator('.mentor-panel').isVisible(), false);

      await ask.focus(); await page.keyboard.press('Enter');
      assert.equal(await page.evaluate(() => document.activeElement.textContent), 'The ladder that takes your weight away');
      await page.keyboard.press('Escape');
      assert.equal(await page.evaluate(() => document.activeElement.textContent), 'Ask the engineer');
      assert.deepEqual(await page.evaluate(() => left), []);

      await ask.click();
      const slider = page.getByRole('slider');
      await slider.focus();
      for (let i = 0; i < 28; i++) await page.keyboard.press('ArrowLeft');
      assert.match(await page.locator('.mentor-result').textContent(), /^✓ You feel 0\.25\sg/);
      assert.match(await page.locator('.mentor-spoken').textContent(), /14\.0 m\. You feel 0\.25\sg.*Exactly half way/);
      await page.getByRole('button', { name: 'Next question' }).click();
      await page.getByRole('button', { name: 'Skip this one' }).click();
      await page.getByRole('button', { name: 'Skip this one' }).click();
      assert.deepEqual((await page.evaluate(() => left)).map(o => [o.outcome, o.last]), [['done', false], ['skipped', false], ['skipped', true]]);
      assert.equal(await page.locator('.mentor-panel').isVisible(), false);
      console.log(`PASS ${size}: shut until asked, keyboard, spoken result, skip`);

      let lessons = 0;
      for (const checkpoint of await page.evaluate(() => checkpoints)) {
        await page.evaluate(id => { mentor.show(id); left.length = 0; }, checkpoint);
        await ask.click();
        for (let last = false; !last; lessons++) {
          const name = await page.evaluate(() => mentor.lesson);
          await checkLesson(page, name, size);
          for (const link of await page.$$eval('.mentor-ship a', all => all.map(a => new URL(a.href).pathname))) {
            assert.ok(fs.existsSync(path.join(WEB, link, 'index.html')) || link.startsWith('/engineering/'), link);
          }
          await page.getByRole('button', { name: 'Show me' }).click();
          assert.ok(await page.locator('.mentor-learned').isVisible(), name);
          await checkLesson(page, `${name} answered`, size);
          if (pictures) {
            await page.evaluate(() => { document.querySelectorAll('.mentor details').forEach(d => { d.open = false; }); });
            await page.screenshot({ path: path.join(pictures, `${size}-${name}.png`) });
          }
          await page.locator('.mentor-act button').first().click();
          last = await page.evaluate(() => left.at(-1).last);
        }
      }
      assert.deepEqual(errors, []);
      console.log(`PASS ${size}: ${lessons} lessons fit, answer and lead on${axeFile ? ', no WCAG 2.1 A or AA violation' : ''}`);
    }
  } finally {
    await browser.close();
    server.close();
  }
});
