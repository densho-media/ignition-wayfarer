// Plays the phone page once in an emulated phone (EMU+SW): node phone.mjs <site> <out prefix> [hold seconds]
import { createRequire } from 'node:module';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const [site, out, hold = '2'] = process.argv.slice(2);
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm' };
const server = http.createServer((ask, answer) => {
  const file = path.join(site, decodeURIComponent(ask.url.split('?')[0]));
  if (!fs.existsSync(file) || fs.statSync(file).isDirectory()) return answer.writeHead(404).end();
  answer.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream', 'content-length': fs.statSync(file).size, 'cache-control': 'max-age=600' });
  fs.createReadStream(file).pipe(answer);
}).listen(0);
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true })).newPage();
page.on('pageerror', e => console.log('PAGE', String(e).slice(0, 300)));
const release = JSON.parse(fs.readFileSync(path.join(site, 'release.json')));
await page.goto(`http://127.0.0.1:${server.address().port}/${release.experiences.play.page}?phone-test&hold=${hold}`);
await page.waitForSelector('#phone-test button');
await page.screenshot({ path: out + '_start.png' });
await page.tap('#phone-test button');
let asked = 0, text = '';
for (const end = Date.now() + 1500e3; Date.now() < end;) {
  await page.waitForTimeout(2000);
  const seen = await page.evaluate(() => ({ labels: [...document.querySelectorAll('#phone-test button')].map(b => b.textContent), text: document.querySelector('#phone-test pre')?.textContent, kept: localStorage.wfPhoneTest })).catch(() => null);
  if (seen?.kept) fs.writeFileSync(out + '_kept.json', seen.kept);
  if (seen?.labels.includes('Yes')) { await page.screenshot({ path: `${out}_ask${asked++}.png` }); await page.tap('#phone-test button'); }
  if (seen?.labels.includes('Copy')) { text = seen.text; await page.screenshot({ path: out + '_done.png' }); break; }
}
fs.writeFileSync(out + '.txt', text);
console.log(text || 'not finished');
await browser.close();
server.close();
