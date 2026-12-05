// Engineering · Human limits: the working week under thrust (FX-M5). Plays lab/studies/sustained-burn on the page's body model
// (week-model.js over human-model.js). Time is compressed and the page says by how much; every verdict is the study's.
import { init } from './human-model.js';
import { initWeek, newWeek, advance } from './week-model.js';
const $ = s => document.querySelector(s);
const DATA = 'human_g.json';
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const WORD = { SUSTAINABLE: 'Sustainable', OPERATIONAL: 'Works, not sustainable', CONSCIOUS: 'Conscious, cannot work', SURVIVES: 'Survives, loses consciousness', 'DOES NOT SURVIVE': 'Does not survive' };
const SYS = { breath: 'lungs', heart: 'heart', vascular: 'vessels', web: 'tendons', bone: 'bone', metabolic: 'energy', neural: 'nerves' };
const BLOCK_ICON = { sleep: 'Sleep', watch: 'Watch', maintenance: 'Repair', living: 'Meals and exercise' };
let W, D, wk = null, trace = [], raf = 0, last = 0;
const ui = { calm: matchMedia('(prefers-reduced-motion: reduce)').matches };
window.__week = { ready: false };

async function boot() {
  if (!$('#wk')) return;
  D = init(await (await fetch(DATA)).json()); W = initWeek(D.week);
  const g = $('#wk-g'), out = $('#wk-g-out');
  g.addEventListener('input', () => { out.textContent = `${(+g.value).toFixed(2)} G`; reset(); });
  $('#wk-body').addEventListener('change', reset);
  $('#wk-play').addEventListener('click', () => (raf ? pause() : play()));
  $('#wk-skip').addEventListener('click', () => { if (!wk || wk.done) reset(); while (!wk.done) push(advance(wk)); pause(); show(); });
  addEventListener('resize', draw);
  reset();
  window.__week = { ready: true, W, run: (body, gv) => { $('#wk-body').value = body; $('#wk-g').value = gv; reset(); while (!wk.done) push(advance(wk)); show(); return wk; }, state: () => wk };
}

function reset() {
  pause(); wk = newWeek($('#wk-body').value, +$('#wk-g').value); trace = []; $('#wk-play').textContent = 'Live the week'; show();
}
function push(r) { if (r && wk.i % 3 === 0) trace.push([wk.s.t, r.worst, wk.conscious]); }
function play() {
  if (!wk || wk.done) reset();
  $('#wk-play').textContent = 'Pause'; last = performance.now();
  const loop = now => {
    const sim = Math.min(0.1, (now - last) / 1000) * W.compression * (ui.calm ? 4 : 1); last = now;
    for (let t = 0; t < sim && !wk.done; t += wk.dt) push(advance(wk));
    show(); raf = wk.done ? 0 : requestAnimationFrame(loop);
    if (wk.done) $('#wk-play').textContent = 'Live it again';
  };
  raf = requestAnimationFrame(loop);
}
function pause() { if (raf) cancelAnimationFrame(raf); raf = 0; if (wk && !wk.done) $('#wk-play').textContent = 'Continue'; }

function show() {
  const r = wk.last, day = Math.min(wk.days, wk.d + 1);
  $('#wk-now').innerHTML = r ? `<p><b>Day ${day} of ${wk.days}, ${String(Math.floor(r.hour)).padStart(2, '0')}:00</b> · ${BLOCK_ICON[r.block] || r.block}${wk.conscious ? '' : ' · <b class="bad">unconscious, laid flat</b>'}</p>
    <p class="meta">Capability ${Math.round(100 * r.capability)} % · oxygen ${r.sat.toFixed(0)} % · pulse ${Math.round(r.hr)}/min · arms ${Math.round(100 * r.motor)} % · strain ${Math.round(100 * r.worst)} %${r.worst_channel ? ` (${SYS[r.worst_channel]})` : ''}</p>`
    : `<p class="meta">${W.bodies[wk.body].label} at ${wk.g.toFixed(2)} G for ${wk.days} days. Press play, or skip to the verdict.</p>`;
  const v = wk.done ? wk : null, rows = wk.rows, okDays = rows.filter(x => x.operational).length;
  const steps = [['Survives', v ? v.survives : wk.alive, v ? '' : 'so far'],
    ['Stays conscious', v ? v.conscious : wk.conscious, wk.loc ? `lost on day ${wk.loc.day} during ${BLOCK_ICON[wk.loc.block].toLowerCase()} (${SYS[wk.loc.cause] || 'brain'})` : ''],
    ['Does the work', v ? v.operational : rows.every(x => x.operational), `${okDays} of ${rows.length} days done`],
    ['Keeps it up', v ? v.verdict === 'SUSTAINABLE' : null, v && v.why.length ? v.why.join('; ') : rows.length ? `morning strain ${Math.round(100 * rows[rows.length - 1].morning_strain)} %` : '']];
  $('#wk-ladder').innerHTML = steps.map(([l, ok, note]) => `<li class="${ok === null ? '' : ok ? 'ok' : 'no'}"><b>${l}</b> ${ok === null ? '…' : ok ? 'yes' : 'no'}${note ? ` <span class="meta">${note}</span>` : ''}</li>`).join('')
    + (v ? `<li class="wk-verdict"><b>${WORD[v.verdict]}</b></li>` : '');
  draw();
}

function draw() {
  const c = $('#wk-canvas'); if (!c) return;
  const w = c.clientWidth || 720, h = Math.round(w < 480 ? 180 : 220), dpr = devicePixelRatio || 1;
  c.width = w * dpr; c.height = h * dpr; c.style.height = `${h}px`;
  const x = c.getContext('2d'); x.setTransform(dpr, 0, 0, dpr, 0, 0); x.clearRect(0, 0, w, h);
  const L = 36, R = 8, T = 10, B = 22, days = wk.days, X = t => L + (w - L - R) * t / (days * 86400), Y = v => T + (h - T - B) * (1 - Math.min(1.25, v) / 1.25);
  x.fillStyle = css('--bg'); x.fillRect(0, 0, w, h);
  // the schedule: sleep shaded, work blocks outlined
  for (let d = 0; d < days; d++) { let t0 = d * 86400; for (const b of W.schedule) { const t1 = t0 + b.h * 3600;
    if (b.block === 'sleep') { x.fillStyle = css('--line'); x.globalAlpha = 0.35; x.fillRect(X(t0), T, X(t1) - X(t0), h - T - B); x.globalAlpha = 1; }
    t0 = t1; } }
  x.strokeStyle = css('--line-strong'); x.lineWidth = 1; x.font = `11px ${css('--mono')}`; x.fillStyle = css('--muted');
  for (const v of [0, 0.5, 1]) { x.beginPath(); x.moveTo(L, Y(v)); x.lineTo(w - R, Y(v)); x.stroke(); x.fillText(`${v * 100}%`, 2, Y(v) + 4); }
  for (let d = 0; d <= days; d++) x.fillText(d === days ? '' : `d${d + 1}`, X(d * 86400) + 3, h - 6);
  x.strokeStyle = css('--bad'); x.setLineDash([4, 3]); x.beginPath(); x.moveTo(L, Y(1)); x.lineTo(w - R, Y(1)); x.stroke(); x.setLineDash([]);
  x.lineWidth = 2; let prev = null;
  for (const [t, v, awake] of trace) { x.strokeStyle = awake ? (v > W.rules.harm_strain ? css('--action') : css('--good')) : css('--bad');
    if (prev) { x.beginPath(); x.moveTo(X(prev[0]), Y(prev[1])); x.lineTo(X(t), Y(v)); x.stroke(); } prev = [t, v]; }
}

boot();
