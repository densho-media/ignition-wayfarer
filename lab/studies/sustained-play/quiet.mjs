// A real background tab: play with the ship's sound on (or off), hold a key, put another tab in front, watch, come back. EMU+SW, raw DevTools.
// node quiet.mjs <site> <port> <sound 0|1> <hash> <out> [hidden seconds]
import { browser, sleep, rate } from './cdp.mjs'; import { serve } from './lib.mjs'; import fs from 'node:fs'; import path from 'node:path';
const [site, port, sound, hash, out, hiddenS = '40'] = process.argv.slice(2), web = serve(path.resolve(site));
const release = JSON.parse(fs.readFileSync(path.join(site, 'release.json'))), seen = { site, sound: +sound, hash };
const b = await browser({ port: +port });
try {
  const t = await b.tab(null, { mobile: 1 }), other = await b.tab(null, { shim: false });
  await t.s('Page.addScriptToEvaluateOnNewDocument', { source: `if (${sound} && !localStorage['wayfarer-sound']) localStorage['wayfarer-sound'] = JSON.stringify({on: true, volume: 1, captions: false, ship: true, suit: true, cue: false, voice: false});` });
  await t.front();
  await t.s('Page.navigate', { url: web.base + release.experiences.play.page + '#' + hash });
  await t.until("window.wayfarerPlay?.state==='running' && window.wayfarerSession", 200); await sleep(6000);
  for (const type of ['mousePressed', 'mouseReleased']) await t.s('Input.dispatchMouseEvent', { type, x: 400, y: 150, button: 'left', clickCount: 1 });
  await sleep(1500);
  const state = () => t.js(`(() => ({ sound: window.wayfarerSound?.state() ?? null, vis: document.visibilityState, raf: wfCount.raf, timers: wfCount.timeout + wfCount.interval, busy: wfCount.busy, clock: window.wayfarerSession?.clock_s, at: window.wayfarerWalk ? [window.wayfarerWalk.x, window.wayfarerWalk.y, window.wayfarerWalk.z] : null, now: performance.now() }))()`);
  for (let i = 0; i < 20; i++) { seen.playing = await state(); if (!+sound || seen.playing.sound?.level > 0.0005) break; await sleep(500); }
  let u = b.usage(); await sleep(8000); seen.shown = rate(u, b.usage());
  await t.s('Input.dispatchKeyEvent', { type: 'keyDown', key: 'ArrowUp', code: 'ArrowUp', windowsVirtualKeyCode: 38 }); await sleep(1500);
  seen.at_hide = await state();
  await other.front(); await sleep(4000);
  seen.hidden_start = await state(); u = b.usage(); await sleep(+hiddenS * 1000); seen.hidden = rate(u, b.usage()); seen.hidden_end = await state();
  await t.front(); await sleep(3000); seen.back = await state();
  for (let i = 0; i < 20 && +sound; i++) { const s = await state(); if (s.sound?.level > 0.0005) { seen.heard_again = s.sound; break; } await sleep(500); }
  await sleep(3000); const a = await state(); await sleep(4000); const z = await state();
  seen.still_walking_by_itself = a.at && z.at ? Math.hypot(...a.at.map((v, i) => v - z.at[i])) : null; seen.clock_runs = z.clock > a.clock; seen.frames_after = z.raf - a.raf;
  await t.s('Input.dispatchKeyEvent', { type: 'keyDown', key: 'ArrowUp', code: 'ArrowUp', windowsVirtualKeyCode: 38 }); await sleep(4000); const w = await state();
  await t.s('Input.dispatchKeyEvent', { type: 'keyUp', key: 'ArrowUp', code: 'ArrowUp', windowsVirtualKeyCode: 38 }); seen.key_works_again = w.at && z.at ? Math.hypot(...w.at.map((v, i) => v - z.at[i])) : null;
  seen.errors = b.logs.filter(l => /ERR|EXC |error/i.test(l[2])).slice(0, 5);
} catch (e) { seen.error = String(e.stack || e).slice(0, 600); }
fs.writeFileSync(out, JSON.stringify(seen, null, 1)); console.log(JSON.stringify(seen)); await b.close(); web.server.close(); process.exit(0);
