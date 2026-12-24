// On demand (needs Playwright): node tests/verify_trainee_browser.cjs. The apprenticeship state in a real browser's own storage:
// a page change and a reload resume, storage the browser refuses (a sandboxed frame) and a full quota leave the visit running.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { chromium } = require('playwright');

const MODULE = fs.readFileSync(path.join(__dirname, '../web/play/trainee-state.js'));
const PAGE = '<!doctype html><script type="module">import * as T from "/trainee-state.js"; window.T = T; window.t = T.openTrainee();</script>';
const SANDBOXED = '<!doctype html><iframe sandbox="allow-scripts" src="/visit"></iframe>';

const server = http.createServer((request, response) => {
  const isModule = request.url === '/trainee-state.js';
  response.writeHead(200, { 'Content-Type': isModule ? 'text/javascript' : 'text/html', 'Access-Control-Allow-Origin': '*' });
  response.end(isModule ? MODULE : request.url === '/sandboxed' ? SANDBOXED : PAGE);
});

server.listen(0, '127.0.0.1', async () => {
  const site = `http://127.0.0.1:${server.address().port}`;
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const ready = frame => frame.waitForFunction(() => window.t);
    const read = frame => frame.evaluate(() => ({ at: t.state.at, stop: t.state.stops.yard, saved: t.saved, problem: t.problem }));

    await page.goto(`${site}/visit`); await ready(page);
    await page.evaluate(() => { t.followRoute(); t.visit('yard'); t.reachStop('qa'); });
    await page.reload(); await ready(page);
    assert.deepEqual(await read(page), { at: 'yard', stop: 'qa', saved: true, problem: null });
    await page.goto(`${site}/another-page`); await ready(page);
    assert.equal((await read(page)).at, 'yard');
    console.log('PASS reload and page change resume the stop');

    await page.evaluate(() => localStorage.setItem(T.STORE_KEY, '{broken'));
    await page.reload(); await ready(page);
    assert.deepEqual(await read(page), { at: null, stop: undefined, saved: false, problem: 'unreadable' });
    console.log('PASS an unreadable record starts afresh');

    await page.evaluate(() => {
      localStorage.clear();
      for (let size = 1 << 22; size >= 1; size >>= 1) for (let i = 0; ; i++) { try { localStorage.setItem(`fill-${size}-${i}`, 'x'.repeat(size)); } catch { break; } }
      t.followRoute(); t.complete();
    });
    assert.deepEqual(await read(page), { at: 'lift', stop: undefined, saved: false, problem: 'unreadable' });
    await page.evaluate(() => { localStorage.clear(); t.complete(); });
    assert.equal((await read(page)).saved, true);
    console.log('PASS a full store keeps the visit in memory and saves once there is room');

    await page.goto(`${site}/sandboxed`);
    const frame = page.frames()[1];
    await ready(frame);
    assert.equal(await frame.evaluate(() => { try { return !!localStorage; } catch (error) { return error.name; } }), 'SecurityError');
    await frame.evaluate(() => { t.exploreFreely('flight'); });
    assert.deepEqual(await read(frame), { at: 'flight', stop: undefined, saved: false, problem: 'storage' });
    console.log('PASS refused storage leaves free entry working');
  } finally {
    await browser.close();
    server.close();
  }
});
