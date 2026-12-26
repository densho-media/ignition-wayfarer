// One long visit of free play in one tab, EMU+SW: rounds of walk -> spacewalk -> walk -> helm, moving and flying in each, until --minutes are over.
// node sustain.mjs --site <dir> --out <json> [--minutes 22] [--shape portrait] [--reduced 1] [--skip-drawing 1] [--args "..."] [--sound 1] [--shots <prefix>]
import fs from 'node:fs';
import { open, option, sleep } from './lib.mjs';
const MINUTES = +option('minutes', 22), HOLD_DRAWING = !!option('skip-drawing'), SHOTS = option('shots', '');
const g = await open({ site: option('site'), shape: option('shape', 'landscape'), reduced: !!option('reduced'), sound: !!option('sound'), args: option('args', '').split(' ').filter(Boolean) });
const visit = { class: 'EMU+SW', site: option('site'), shape: option('shape', 'landscape'), reduced: !!option('reduced'), drawing_skipped: HOLD_DRAWING, args: option('args', ''), minutes: MINUTES, legs: [] };
const save = () => fs.writeFileSync(option('out'), JSON.stringify(visit, null, 1));
const scene = () => g.ask(() => window.wayfarerTouch?.scene);
const session = () => g.ask(() => { const s = window.wayfarerSession || {}; return { clock_s: s.clock_s, changes: s.changes, kept: s.kept_views, phase: s.flight?.phase, day: s.flight?.met_s }; });
const { width, height } = g.viewport;
async function hold(dx, dy, ms) {
  // a finger that lands, slides to the rim and stays: the stick held
  await g.ask(([x, y, a, b, t]) => new Promise(done => {
    const c = document.getElementById('canvas'), id = 900 + Math.floor(performance.now() % 1000);
    const send = (kind, px, py) => { const f = new Touch({ identifier: id, target: c, clientX: px, clientY: py, pageX: px, pageY: py }), d = kind === 'touchend' ? [] : [f]; c.dispatchEvent(new TouchEvent(kind, { bubbles: true, cancelable: true, touches: d, targetTouches: d, changedTouches: [f] })); };
    send('touchstart', x, y);
    const began = performance.now(); const every = setInterval(() => { const n = performance.now() - began; send('touchmove', x + a * Math.min(1, n / 250), y + b * Math.min(1, n / 250)); if (n >= t) { clearInterval(every); send('touchend', x + a, y + b); done(0); } }, 50);
  }), [width * 0.15, height * 0.72, dx, dy, ms]);
}
const look = (dx, dy) => g.ask(([x, y, a, b]) => window.wfProbe.drag(x, y, a, b, 400), [width * 0.6, height * 0.35, dx, dy]);
const began = Date.now(), minutes = () => (Date.now() - began) / 60000;
async function measured(name, play) {
  const from = await g.now(), at = await scene();
  await play();
  const f = await g.ask(t => window.wfProbe.spread(t), from), to = await scene();
  return { name, at: at?.pos, to: to?.pos, frames: f.frames, gap: f.gap, step: f.step, draws: f.draws };
}
let round = 0;
try {
  visit.cold = await g.go();
  await g.welcomed();
  if (HOLD_DRAWING) await g.ask(() => { window.wfProbe.holdDrawing = true; });
  await sleep(3000);
  while (minutes() < MINUTES) {
    round++;
    const note = async (view, change, played) => { const leg = { round, minute: +minutes().toFixed(2), view, change, played, memory: await g.memory(), session: await session() }; visit.legs.push(leg); save();
      console.log(leg.minute, view, change ? `${change.ready}/${change.handled} gap ${change.longest_gap}` : '', `gap ${played.gap.p50}/${played.gap.p95}/${played.gap.longest} step ${played.step.p50}`, JSON.stringify(leg.memory), played.at, played.to);
      if (SHOTS && (round === 1 || minutes() > MINUTES - 3)) await g.shot(`${SHOTS}_r${round}_${view}.png`); };
    const walk = async () => { await hold(0, -60, 9000); await look(120, 0); await hold(0, -60, 9000); await look(-120, 10); await sleep(4000); };
    if (round === 1) await note('interior', null, await measured('walk', walk));
    let change = await g.change('exc.eva', 'exterior');
    await note('exterior', change, await measured('fly', async () => { await sleep(1500); if (await g.button('evaops.grab')) await g.press('evaops.grab'); await hold(0, -60, 5000); await hold(0, 60, 3000); if (await g.button('evaops.go')) await g.press('evaops.go'); await sleep(8000); await look(80, 20); await sleep(8000); }));
    change = await g.change('evaops.exit', 'interior');
    await note('interior', change, await measured('walk', walk));
    change = await g.change('exc.helm', 'helm');
    await note('helm', change, await measured('steer', async () => { await sleep(1000); for (let i = 0; i < 3; i++) { if (await g.button('helm.warp_up')) await g.press('helm.warp_up'); await sleep(700); } await look(150, 0); await sleep(9000); await look(-150, 0); await sleep(6000); for (let i = 0; i < 3; i++) { if (await g.button('helm.warp_down')) await g.press('helm.warp_down'); await sleep(500); } }));
    change = await g.change('helm.inside', 'interior');
    await note('interior', change, await measured('walk', walk));
  }
} catch (e) { visit.failure = String(e.message).slice(0, 400); await g.shot(option('out') + '.failure.png'); }
visit.rounds = round; visit.lasted_min = +minutes().toFixed(1);
visit.errors = await g.errors(); visit.refused = g.refused; visit.http404 = g.sent.filter(s => s[1] === 404);
save(); console.log('END', visit.lasted_min, visit.failure || 'ok', JSON.stringify(visit.errors), JSON.stringify(visit.refused), JSON.stringify(visit.http404));
await g.close();
