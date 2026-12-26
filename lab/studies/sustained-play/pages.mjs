// The Luna Yard and Ship 3D pages, EMU+SW: node pages.mjs <site> <folder> [portrait|landscape|desktop]
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { serve, sleep } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [site, folder, shape = 'desktop'] = process.argv.slice(2); fs.mkdirSync(folder, { recursive: true });
const web = serve(path.resolve(site)), out = { class: 'EMU+SW', site, shape };
const view = { portrait: { width: 390, height: 844 }, landscape: { width: 844, height: 390 }, desktop: { width: 1280, height: 720 } }[shape];
const ONLY = process.argv[5]; const PAGES = {
  yard: ['engineering/build/#visit-ship', '!!window.buildSeq', "document.getElementById('vload').click()", '!!(window.buildSeq.visit() && window.buildSeq.visit().live)', ['[...document.querySelectorAll("canvas")].sort((a,b)=>b.getBoundingClientRect().width*b.getBoundingClientRect().height-a.getBoundingClientRect().width*a.getBoundingClientRect().height)[0]', 120]],
  ship3d: ['viewer/', '!!(window.wayfarer && window.wayfarer.model)', null, null, ["[...document.querySelectorAll(\"canvas\")].sort((a,b)=>b.clientWidth-a.clientWidth)[0]", 80]],
};
const b = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
for (const [name, [url, ready, start, live, [canvas, drag]]] of Object.entries(PAGES).filter(e => !ONLY || e[0] === ONLY)) {
  const c = await b.newContext({ viewport: view, deviceScaleFactor: shape === 'desktop' ? 1 : 2, hasTouch: shape !== 'desktop', isMobile: shape !== 'desktop' }), p = await c.newPage(), bad = []; const sent0 = web.sent.length;
  p.on('pageerror', e => bad.push(String(e).slice(0, 200))); p.on('console', m => m.type() === 'error' && bad.push(m.text().slice(0, 200)));
  await p.addInitScript(() => { const raf = window.requestAnimationFrame.bind(window); window.wfDrawn = []; window.wfCalls = 0; window.requestAnimationFrame = f => raf(t => { const a = performance.now(), n = window.wfCalls; f(t); if (window.wfCalls > n) window.wfDrawn.push([a, performance.now() - a, window.wfCalls - n]); });
    for (const k of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced']) { const o = WebGL2RenderingContext.prototype[k]; WebGL2RenderingContext.prototype[k] = function (...a) { window.wfCalls++; return o.apply(this, a); }; } });
  const r = out[name] = {}, t0 = Date.now();
  try { await p.goto(web.base + url); await p.waitForFunction(ready, null, { timeout: 100000 }); if (start) { await p.evaluate(start); await p.waitForFunction(live, null, { timeout: 100000 }); } r.ready_ms = Date.now() - t0; await sleep(6000);
    await p.screenshot({ path: path.join(folder, `p_${name}_${shape}.png`) });
    const from = await p.evaluate(() => performance.now()); const box = await p.evaluateHandle(canvas).then(h => h.asElement().boundingBox());
    await p.mouse.move(box.x + box.width * .4, box.y + box.height * .4); await p.mouse.down(); for (let i = 0, end = Date.now() + 9000; Date.now() < end; i++) { await p.mouse.move(box.x + box.width * .4 + Math.sin(i / 6) * drag, box.y + box.height * .4 + i % 8); await sleep(100); } await p.mouse.up();
    r.moving = await p.evaluate(a => { const f = window.wfDrawn.filter(x => x[0] > a), g = f.slice(1).map((x, i) => x[0] - f[i][0]).sort((x, y) => x - y), s = f.map(x => x[1]).sort((x, y) => x - y); return { frames: f.length, gap_p50: g[g.length >> 1], gap_p95: g[Math.floor(g.length * .95)], step_p50: s[s.length >> 1], draws: f.at(-1)?.[2] }; }, from);
    await sleep(3000); const idle = await p.evaluate(() => window.wfDrawn.length); await sleep(5000); r.frames_in_5s_at_rest = await p.evaluate(n => window.wfDrawn.length - n, idle);
    const d = await c.newCDPSession(p); await d.send('HeapProfiler.collectGarbage'); const h = await d.send('Runtime.getHeapUsage'); r.js_mb = +(h.usedSize / 1e6).toFixed(1); r.buffers_mb = +((h.backingStorageSize ?? 0) / 1e6).toFixed(1);
  } catch (e) { r.error = String(e).slice(0, 300); await p.screenshot({ path: path.join(folder, `p_${name}_${shape}_failed.png`) }).catch(() => {}); }
  r.sent_mb = +(web.sent.slice(sent0).reduce((s, x) => s + (x[1] > 404 ? x[1] : 0), 0) / 1e6).toFixed(2); r.missing = web.sent.slice(sent0).filter(x => x[1] === 404); r.errors = bad; await c.close();
}
fs.writeFileSync(path.join(folder, `pages_${shape}.json`), JSON.stringify(out, null, 1)); console.log(JSON.stringify(out)); await b.close(); web.server.close();
