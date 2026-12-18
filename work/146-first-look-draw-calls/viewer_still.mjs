// The full viewer's canvas at a #cam= bookmark, for side-by-side comparison with the first look.  node viewer_still.mjs <site> <out.png> <cam> [phone|desktop]
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { createReadStream, existsSync, statSync } from 'node:fs';
import { join, resolve, extname } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const [siteArg, outFile, cam, profileName = 'phone'] = process.argv.slice(2);
const site = resolve(siteArg);
const TYPES = { '.js': 'text/javascript', '.html': 'text/html', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm' };
const server = createServer((q, r) => {
  let f = join(site, decodeURIComponent(q.url.split(/[?#]/)[0]).replace('/ignition-wayfarer/', ''));
  if (existsSync(f) && statSync(f).isDirectory()) f = join(f, 'index.html');
  if (!existsSync(f)) { r.writeHead(404).end(); return; }
  r.writeHead(200, { 'Content-Type': TYPES[extname(f)] ?? 'application/octet-stream' });
  createReadStream(f).pipe(r);
}).listen(0, '127.0.0.1');
await new Promise((ok) => server.once('listening', ok));
const profiles = { phone: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 } };
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await (await browser.newContext(profiles[profileName])).newPage();
await page.goto(`http://127.0.0.1:${server.address().port}/ignition-wayfarer/viewer/#cam=${cam}`);
await page.waitForFunction('window.wayfarer && window.wayfarer.model', null, { timeout: 240000 });
await page.waitForTimeout(4000);
await page.locator('canvas').first().screenshot({ path: outFile });
await browser.close();
server.close();
