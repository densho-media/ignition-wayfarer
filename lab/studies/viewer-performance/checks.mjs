import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync } from 'node:fs';
import { execSync } from 'node:child_process';

const require = createRequire(import.meta.url);
let playwright;
try { playwright = require('playwright'); } catch { playwright = require(`${execSync('npm root -g').toString().trim()}/playwright`); }
const [url, out, multiDraw = 'on'] = process.argv.slice(2);
if (!url || !out) throw new Error('usage: node checks.mjs <viewer url> <output folder> [multi-draw on|off]');
mkdirSync(out, { recursive: true });
const browser = await playwright.chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const errors = [];

async function open(hash = '') {
  const page = await browser.newPage({ viewport: { width: 640, height: 400 } });
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  if (multiDraw === 'off') await page.addInitScript(() => {
    const { getExtension, getSupportedExtensions } = WebGL2RenderingContext.prototype;
    WebGL2RenderingContext.prototype.getExtension = function (n) { return n === 'WEBGL_multi_draw' ? null : getExtension.call(this, n); };
    WebGL2RenderingContext.prototype.getSupportedExtensions = function () { return getSupportedExtensions.call(this).filter(n => n !== 'WEBGL_multi_draw'); };
  });
  await page.goto(`${url}${hash}`);
  await page.waitForFunction(() => window.wayfarer?.stats.ready_ms, null, { timeout: 120000 });
  return page;
}
const captionPlaces = page => page.evaluate(() => [...document.querySelectorAll('#captions > *')].map(e => [e.textContent, e.style.cssText]));
async function still(page, name) {
  const data = await page.evaluate(() => { const w = window.wayfarer; w.renderer.setAnimationLoop(null); (w.draw ? w.draw() : w.renderer.render(w.model.parent, w.camera)); return w.renderer.domElement.toDataURL('image/png'); });
  writeFileSync(`${out}/${name}.png`, Buffer.from(data.split(',')[1], 'base64'));
}

async function idle() {
  const page = await open();
  const drawnIn = ms => page.evaluate(ms => new Promise(done => { const s = window.wayfarer.stats, n = s.renders; setTimeout(() => done(s.renders - n), ms); }), ms);
  await page.waitForTimeout(3000);
  const still_frames_6s = await drawnIn(6000);
  const hovering = drawnIn(6000);
  for (let i = 0; i < 28; i++) { await page.mouse.move(200 + 8 * i, 200); await page.waitForTimeout(150); }
  const hover_frames_6s = await hovering;
  await page.close();
  return { still_frames_6s, hover_frames_6s };
}

async function disposal() {
  const page = await open();
  const cycles = await page.evaluate(async () => {
    const w = window.wayfarer, seen = [];
    for (let i = 0; i < 3; i++) {
      for (const s of ['subsystem', 'engine', 'hybrid']) { await w.update(x => { x.style = s; }); (w.draw ? w.draw() : w.renderer.render(w.model.parent, w.camera)); }
      w.resetAppearance(); (w.draw ? w.draw() : w.renderer.render(w.model.parent, w.camera));
      seen.push({ geometries: w.renderer.info.memory.geometries, textures: w.renderer.info.memory.textures });
    }
    return seen;
  });
  const left = await page.evaluate(() => { const w = window.wayfarer, r = w.renderer; dispatchEvent(new PageTransitionEvent('pagehide'));
    return { context_lost: r.getContext().isContextLost(), batches_left: w.model.parent.children.filter(o => o.isBatchedMesh).length }; });
  await page.close();
  return { cycles, left };
}

async function hiding() {
  const page = await open();
  const result = await page.evaluate(async () => {
    const w = window.wayfarer, scene = w.model.parent, triangles = () => { (w.draw ? w.draw() : w.renderer.render(scene, w.camera)); return w.renderer.info.render.triangles; };
    const before = triangles(), r = w.records.find(x => x.meshes[0].geometry.index?.count > 3000 && x.meshes[0].visible);
    await w.update(s => s.overrides.set(`n:${r.id}`, 'HIDDEN'));
    const hidden = triangles();
    w.showAll();
    await new Promise(done => setTimeout(done, 0));
    return { part: r.id, before, hidden, part_triangles: r.meshes.reduce((n, m) => n + m.geometry.index.count / 3, 0), shown_again: triangles() };
  });
  await page.close();
  return result;
}

async function scene(name, hash) {
  const page = await open(hash);
  await page.waitForTimeout(2500);
  const captions = await captionPlaces(page);
  await still(page, name);
  await page.close();
  return captions;
}

const SCENES = { size: '#view=side&size=ship', cutaway: '#view=threequarter&cut=1', drive: '#cam=-260,30,70,-190,0,0&drive=SUSTAINED',
                 drive_engine: '#cam=-260,30,70,-190,0,0&style=engine&drive=SUSTAINED', fuel: '#view=side&fuel=feed', brow: '#cam=215,6,12,185,0,0',
                 focus_mixed: '#view=aft&style=subsystem&focus=a:Assembly_DRIVE&look=cyan&ctx=hologram' };
const names = Object.keys(SCENES), captions = {};
const scenes = async list => { for (const n of list) captions[n] = await scene(n, SCENES[n]); };
const [disposed, hidden] = await Promise.all([disposal(), hiding(), scenes(names.slice(0, 3)), scenes(names.slice(3))]);
const idled = await idle();
const result = { multi_draw: multiDraw, idle: idled, disposal: disposed, hiding: hidden, captions, errors };
writeFileSync(`${out}/checks.json`, JSON.stringify(result, null, 1) + '\n');
console.log(JSON.stringify(result));
await browser.close();
