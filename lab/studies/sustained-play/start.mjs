// First and second start over a far network (150 ms, 60 Mbit/s), EMU+SW: node start.mjs <base url> <out> <hash>
import { createRequire } from 'node:module'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { READY, sleep } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright'), [base, out, hash = 'interior'] = process.argv.slice(2);
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wf-start-')), c = await chromium.launchPersistentContext(dir, { viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = c.pages()[0], d = await c.newCDPSession(p); let wire = 0;
await p.addInitScript({ path: path.join(path.dirname(fileURLToPath(import.meta.url)), '../../../web/play/phone-probe.js') });
await d.send('Network.enable'); await d.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 60e6 / 8, uploadThroughput: 10e6 / 8 });
d.on('Network.loadingFinished', e => { wire += e.encodedDataLength; });
const until = async (f, v, s) => { for (const end = Date.now() + s * 1000; Date.now() < end; await sleep(25)) { const r = await p.evaluate(f, v).catch(() => null); if (r) return r; } throw new Error('timeout'); };
const rel = await (await fetch(base + 'release.json')).json(), r = { class: 'EMU+SW, 150 ms, 60 Mbit/s', base, hash };
try { for (const run of ['cold', 'warm']) { wire = 0; if (run === 'warm') { await p.goto('about:blank'); await sleep(1500); }
  await p.goto(base + rel.experiences.play.page + '?arg=--&arg=--touch-probe&arg=--probe&arg=--graphics=low#' + hash, { waitUntil: 'commit' });
  const ready = await until(w => window.wfProbe?.said(w), READY[hash], 90); const wire_ready = wire;
  await until(() => window.wayfarerTouch && (window.wayfarerTouch.buttons.length || window.wayfarerTouch.panel.length), null, 60);
  await p.evaluate(() => { window.wfProbe.drag(innerWidth * .6, innerHeight * .32, 60, 0, 200); });
  const touch = await until(w => window.wfProbe.answered.find(a => a[0] > w)?.[1], ready, 60), first = await p.evaluate(() => window.wfProbe.frames.find(f => f[2] > 0)?.[1]);
  await sleep(5000); r[run] = { ready: Math.round(ready), first_picture: Math.round(first), touch: Math.round(touch), wire_to_ready_mb: +(wire_ready / 1e6).toFixed(2), wire_mb: +(wire / 1e6).toFixed(2) }; } } catch (e) { r.error = String(e).slice(0, 200); }
fs.writeFileSync(out, JSON.stringify(r)); console.log(JSON.stringify(r)); await c.close(); fs.rmSync(dir, { recursive: true, force: true });
