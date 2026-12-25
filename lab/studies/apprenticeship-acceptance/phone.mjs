import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const SHAPES = { portrait: { width: 390, height: 844 }, landscape: { width: 844, height: 390 } };
const POLL_MS = 150;
const DRAG_STEPS = 6;

export const option = (name, otherwise) => {
  const i = process.argv.indexOf('--' + name);
  return i > 0 ? process.argv[i + 1] : otherwise;
};
export const flag = name => process.argv.includes('--' + name);

export async function openPhone({ base, shape, reducedMotion, folder }) {
  fs.mkdirSync(folder, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const context = await browser.newContext({ viewport: SHAPES[shape], deviceScaleFactor: 2, isMobile: true, hasTouch: true,
    reducedMotion: reducedMotion ? 'reduce' : 'no-preference' });
  const page = await context.newPage(), devtools = await context.newCDPSession(page);
  const errors = new Set(), refused = new Set();
  page.on('console', m => { if (m.type() === 'error' || /ERROR/.test(m.text())) errors.add(m.text().slice(0, 300)); });
  page.on('pageerror', e => errors.add(String(e).slice(0, 300)));
  page.on('response', r => { if (r.status() >= 400) refused.add(`${r.status()} ${new URL(r.url()).pathname}`); });

  const wait = ms => page.waitForTimeout(ms);
  async function until(what, holds, limitS = 240) {
    const end = Date.now() + limitS * 1000;
    while (Date.now() < end) {
      try {
        const value = await holds();
        if (value) return value;
      } catch (error) {
        if (!/navigat|destroyed|closed/.test(String(error))) throw error;
      }
      await wait(POLL_MS);
    }
    throw new Error(`waited ${limitS} s for ${what}`);
  }
  const fingers = (type, points) => devtools.send('Input.dispatchTouchEvent', { type, touchPoints: points });
  async function tapRect([x, y, width, height], holdMs = 120) {
    await fingers('touchStart', [{ x: x + width / 2, y: y + height / 2, id: 1 }]);
    await wait(holdMs);
    await fingers('touchEnd', []);
  }
  async function rapidTaps([x, y, width, height], taps, everyMs = 40) {
    const sent = [];
    for (let i = 0; i < taps; i++) {
      sent.push(fingers('touchStart', [{ x: x + width / 2, y: y + height / 2, id: 1 }]));
      await wait(everyMs);
      sent.push(fingers('touchEnd', []));
      await wait(everyMs);
    }
    await Promise.all(sent);
  }
  async function drag([x0, y0], [x1, y1], ms = 600) {
    await fingers('touchStart', [{ x: x0, y: y0, id: 1 }]);
    for (let i = 1; i <= DRAG_STEPS; i++) {
      await wait(ms / DRAG_STEPS);
      await fingers('touchMove', [{ x: x0 + (x1 - x0) * i / DRAG_STEPS, y: y0 + (y1 - y0) * i / DRAG_STEPS, id: 1 }]);
    }
    await fingers('touchEnd', []);
  }

  const touchLayer = () => page.evaluate(() => window.wayfarerTouch || null);
  const shipSession = () => page.evaluate(() => window.wayfarerSession || null);
  const button = async id => ((await touchLayer())?.buttons || []).find(([name, , rect]) => name === id && rect[2] > 0);
  const press = async (id, limitS = 60) => tapRect((await until('button ' + id, () => button(id), limitS))[2]);
  const scene = (name, limitS = 300) => until('scene ' + name, async () => {
    const layer = await touchLayer();
    return layer?.scene?.scene === name && (layer.buttons.length || layer.mode) ? layer : null;
  }, limitS);
  async function answerWelcome() {
    for (let i = 0; i < 6; i++) {
      const layer = await touchLayer();
      const start = (layer?.panel || []).find(([label, rect]) => label === 'Start' && rect[2] > 0 && rect[1] > 60);
      if (!start && layer?.mode === '') return;
      if (start) await tapRect(start[1]);
      await wait(1200);
    }
  }
  async function openGame(hash) {
    const release = await (await fetch(base + 'release.json')).json();
    await page.goto(`${base}${release.experiences.play.page}?arg=--&arg=--touch-probe&arg=--graphics=high${hash}`, { waitUntil: 'commit' });
  }
  const picture = name => page.screenshot({ path: path.join(folder, name + '.png'), timeout: 120000 });
  async function finish(result) {
    const record = { shape, reducedMotion, ...result, errors: [...errors], refused: [...refused] };
    fs.writeFileSync(path.join(folder, 'result.json'), JSON.stringify(record, null, 1));
    console.log(JSON.stringify(record, null, 1));
    await browser.close();
  }
  return { page, context, devtools, wait, until, tapRect, rapidTaps, drag, touchLayer, shipSession, button, press, scene, answerWelcome, openGame, picture, finish, size: SHAPES[shape] };
}
