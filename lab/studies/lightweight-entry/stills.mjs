// Lightweight first view (#128): matched stills of the preview and the existing viewer (Explore Ship) at the same camera bookmarks, on
// the phone and desktop profiles. Lab code: nothing in the build, CI or the site reads it.
//
//   node lab/studies/lightweight-entry/stills.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --out <dir>
//
// Poses: the default three-quarter view of each page, and the three viewer bookmarks of the owner's 2026-12-14 screenshots (#104).
// Each still is the canvas element only, after the page reports ready and both pages have drawn a settled frame.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const arg = (name, fallback) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : fallback; };
const BASE = arg('base'), OUT = arg('out');
fs.mkdirSync(OUT, { recursive: true });
const POSES = {
  threequarter: '',
  habitat: 'cam=64.69,-155.21,134.03,67.65,19.59,-11.89',
  bow: 'cam=299.21,-19.67,150.34,80.1,19.36,-14.65',
  aft: 'cam=-382.67,2.37,101.54,-21.51,1.26,2.06',
};
const PROFILES = {
  phone: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, isMobile: false, hasTouch: false },
};
const PAGES = {
  entry: { path: 'lab-entry/', ready: () => window.__entry?.ready_ms != null, settle: () => {} },
  viewer: { path: 'viewer/', ready: () => window.wayfarer?.stats?.ready_ms != null, settle: () => window.wayfarer.wake(3000) },
};

const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const index = [];
for (const [profile, options] of Object.entries(PROFILES)) {
  const context = await browser.newContext(options);
  const page = await context.newPage();
  for (const [pose, hash] of Object.entries(POSES)) {
    for (const [name, spec] of Object.entries(PAGES)) {
      await page.goto('about:blank');
      await page.goto(new URL(spec.path + (hash ? '#' + hash : ''), BASE).href);
      await page.waitForFunction(spec.ready, null, { timeout: 600000, polling: 500 });
      await page.evaluate(spec.settle);
      await page.waitForTimeout(4000);
      const file = `${profile}_${pose}_${name}.png`;
      const clip = await page.evaluate(() => { const r = document.querySelector('canvas#view').getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; });
      await page.screenshot({ path: path.join(OUT, file), clip, timeout: 180000 });
      const info = await page.evaluate((n) => n === 'entry'
        ? { camera: window.__entry.camera(), renderer: window.__entry.renderer }
        : { camera: [...window.wayfarer.camera.position.toArray(), ...window.wayfarer.controls.target.toArray()], calls: window.wayfarer.stats.calls, triangles: window.wayfarer.stats.triangles }, name);
      index.push({ profile, pose, page: name, file, ...info });
      console.log(profile, pose, name, JSON.stringify(info.camera.map((v) => +v.toFixed(1))));
    }
  }
  await context.close();
}
await browser.close();
fs.writeFileSync(path.join(OUT, 'stills.json'), JSON.stringify(index, null, 1));
