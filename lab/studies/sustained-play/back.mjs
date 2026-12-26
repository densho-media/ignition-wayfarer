// Does play go on after a hidden tab? A finger holds the stick, another tab comes in front with the finger still down, then back and a new hold. EMU+SW, raw DevTools.
// node back.mjs <site> <port> <hash> <out> [hidden seconds]
import { browser, sleep } from './cdp.mjs'; import { serve } from './lib.mjs'; import fs from 'node:fs'; import path from 'node:path';
const [site, port, hash, out, hiddenS = '20'] = process.argv.slice(2), web = serve(path.resolve(site)), here = path.dirname(new URL(import.meta.url).pathname);
const release = JSON.parse(fs.readFileSync(path.join(site, 'release.json'))), seen = { class: 'EMU+SW', site, hash, sound: true };
const PROBE = path.join(here, '../../../web/play/phone-probe.js');
const b = await browser({ port: +port });
try {
  const t = await b.tab(null, { shim: false }), other = await b.tab(null, { shim: false });
  await t.s('Emulation.setDeviceMetricsOverride', { width: 844, height: 390, deviceScaleFactor: 2, mobile: true });
  await t.s('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  for (const f of ['shim.js', 'phone-probe.js']) await t.s('Page.addScriptToEvaluateOnNewDocument', { source: fs.readFileSync(f === 'phone-probe.js' ? PROBE : path.join(here, f), 'utf8') });
  await t.s('Page.addScriptToEvaluateOnNewDocument', { source: `if (!localStorage['wayfarer-sound']) localStorage['wayfarer-sound'] = JSON.stringify({on: true, volume: 1, captions: true, ship: true, suit: true, cue: false, voice: false});` });
  await t.front();
  await t.s('Page.navigate', { url: web.base + release.experiences.play.page + '?arg=--&arg=--touch-probe&arg=--graphics=low#' + hash });
  await t.until('window.wayfarerTouch?.buttons.length || window.wayfarerTouch?.panel.length', 200); await sleep(3000);
  for (let i = 0; i < 4; i++) { if (!await t.js("!!window.wfProbe.panel('Start')")) break; await sleep(400); await t.js("(window.wfProbe.tap(window.wfProbe.panel('Start')), 1)"); await sleep(1500); }
  for (const [type, touchPoints] of [['touchStart', [{ x: 500, y: 130 }]], ['touchEnd', []]]) await t.s('Input.dispatchTouchEvent', { type, touchPoints });
  await sleep(2000);
  const grab = await t.js("window.wfProbe.button('evaops.grab') || null");
  if (grab) { await t.js(`(window.wfProbe.tap(${JSON.stringify(grab)}), 1)`); await sleep(1500); }
  const state = () => t.js('({ at: window.wayfarerTouch.scene?.pos, heading: window.wayfarerTouch.scene?.yaw ?? null, sound: window.wayfarerSound?.state() ?? null, vis: document.visibilityState, clock: window.wayfarerSession?.clock_s, raf: wfCount.raf })');
  const finger = (type, points) => t.s('Input.dispatchTouchEvent', { type, touchPoints: points.map(([x, y]) => ({ x, y })) });
  const X = 844 * .15, Y = 390 * .72, far = (a, z) => a && z ? +Math.hypot(...a.map((v, i) => v - z[i])).toFixed(3) : null;
  const press = async () => { finger('touchStart', [[X, Y]]); for (let i = 1; i <= 5; i++) { await sleep(50); finger('touchMove', [[X, Y - 12 * i]]); } };
  const a = await state(); await press(); await sleep(4000); const c = await state(); seen.moved_before = far(a.at, c.at); seen.sound_before = c.sound;
  await other.front(); await sleep(3000); const h = await state(); await sleep(+hiddenS * 1000); const h2 = await state();
  seen.hidden = { vis: h2.vis, moved: far(h.at, h2.at), clock_s: h2.clock - h.clock, frames: h2.raf - h.raf, sound: h2.sound };
  await t.front(); await sleep(500); finger('touchCancel', []).catch(() => {}); finger('touchEnd', []).catch(() => {}); await sleep(3000);
  const d = await state(); await sleep(4000); const e = await state(); seen.drift_after_return = far(d.at, e.at);
  await press(); await sleep(5000); const f = await state(); await finger('touchEnd', []); seen.moved_after = far(e.at, f.at); seen.sound_after = f.sound; seen.clock_runs = f.clock > e.clock; seen.scene = await t.js('window.wayfarerTouch.scene'); seen.buttons = await t.js('window.wayfarerTouch.buttons.map(b => b.id ?? b[0])');
  seen.errors = b.logs.filter(l => /ERR|EXC |error/i.test(l[2])).slice(0, 5);
} catch (e) { seen.error = String(e.stack || e).slice(0, 600); }
fs.writeFileSync(out, JSON.stringify(seen, null, 1)); console.log(JSON.stringify(seen)); await b.close(); web.server.close(); process.exit(0);
