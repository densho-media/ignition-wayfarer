// Engineering · Human limits (engineering/human-g/): the acceleration envelope of the natural human and of the Burn Stack.
// The model is human-model.js, a mirror of lab/studies/human-acceleration/model.py; every parameter comes from human_g.json,
// which also carries check points (tools/web_check.py compares the two). Drawn on one 2D canvas: no model file, no WebGL.
import { init, params, newState, column, step, hold, envelope, longestG, duty, profG, runProfile } from './human-model.js';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const DATA = 'human_g.json';                        // written by tools/story_human.py next to the page (engineering/human-g/)
let D, K;

// ---- the page ----
const ui = { mode: 'envelope', posture: 'couch', mods: new Set(), equipment: 'none', calm: matchMedia('(prefers-reduced-motion: reduce)').matches,
  ride: null, env: null, nat: null };
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const fmtT = t => t === null ? 'no limit in 60 days' : t < 90 ? `${t < 10 ? t.toFixed(1) : Math.round(t)} s` : t < 5400 ? `${Math.round(t / 60)} min` : t < 172800 ? `${(t / 3600).toFixed(1)} h` : `${(t / 86400).toFixed(1)} days`;
const fmtG = g => g === null ? 'below 1.25' : g >= 39 ? 'over 40' : g.toFixed(g < 10 ? 1 : 0);
const modList = () => D.mod_order.filter(m => ui.mods.has(m));
const equip = () => (ui.posture === 'upright' ? ui.equipment : 'none');
const short = () => (ui.mods.size === 0 ? 'Natural' : `Stack ${ui.mods.size}/7`);
const who = () => (ui.mods.size === 0 ? 'Natural human' : (ui.mods.size === 7 ? 'Full Burn Stack' : `${ui.mods.size} of 7 Burnmods`) + ((ui.health ?? 1) < 1 ? `, working at ${Math.round(100 * ui.health)} %` : ''));

// a degraded stack: every fitted Burnmod working at the same share (1 = as designed, 0 = gone back to natural); params(health) fades it
const health = () => Object.fromEntries(modList().map(m => [m, ui.health ?? 1]));
function recompute() {
  $('#health-row').hidden = !ui.mods.size;
  ui.env = envelope(modList(), ui.posture, equip(), health());
  ui.nat = D.envelopes[`${ui.posture}:0`];
  const e = ui.env, day = 86400;
  const rows = [['One minute', 60], ['One hour', 3600], ['One day', day], [`${D.targets.sustained_days} days (the First Ignition burn)`, D.targets.sustained_days * day]];
  $('#e-read').innerHTML = `<h3>${who()}, ${ui.posture === 'couch' ? 'lying down' : 'upright'}</h3><table><thead><tr><th>Held for</th><th>Works</th><th>Conscious</th></tr></thead><tbody>`
    + rows.map(([l, t]) => `<tr><td>${l}</td><td class="num">${fmtG(longestG(e, 'operate', t))} g</td><td class="num">${fmtG(longestG(e, 'conscious', t))} g</td></tr>`).join('')
    + '</tbody></table>' + [3, 10].map(g => { const h = hold(params(modList(), health()), g, D.postures[ui.posture].theta_deg, equip());
      return `<p class="meta">At ${g} g: works for ${fmtT(h.operate)}; ${h.cause ? `stopped by <b>${h.cause === 'brain' ? 'the brain running out of oxygen' : D.channels[h.cause].limit.toLowerCase()}</b>` : 'no body system reaches its limit'}.</p>`; }).join('');
  const lost = D.couplings.filter(c => ui.mods.has(c.has) && !ui.mods.has(c.lacks));
  $('#e-warn').innerHTML = lost.map(c => `<li><b>${D.mods[c.has].name}</b> without <b>${D.mods[c.lacks].name}</b>: ${c.why.toLowerCase()}.</li>`).join('');
  $('#e-warn').hidden = !lost.length;
  if ($('#e-single').open) single();
  draw();
}

// chart: load against duration, both logarithmic
const T0 = 1, T1 = 60 * 86400, GA = 1, GB = 45;
function chart(c, x, w, h) {
  const L = 46, B = 30, R = 12, T = 12, pw = w - L - R, ph = h - T - B;
  const X = t => L + pw * Math.log(clamp(t, T0, T1) / T0) / Math.log(T1 / T0), Y = g => T + ph * (1 - Math.log(g / GA) / Math.log(GB / GA));
  c.font = '12px ' + css('--font'); c.lineWidth = 1; c.textBaseline = 'middle';
  for (const [t, l] of [[1, '1 s'], [10, '10 s'], [60, '1 min'], [600, '10 min'], [3600, '1 h'], [86400, '1 day'], [7 * 86400, '1 week'], [30 * 86400, '30 d']]) {
    c.strokeStyle = css('--line'); c.beginPath(); c.moveTo(X(t), T); c.lineTo(X(t), T + ph); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'center'; if (w > 520 || t !== 600 && t !== 7 * 86400) c.fillText(l, X(t), T + ph + 14);
  }
  for (const g of [1, 2, 3, 5, 10, 20, 40]) {
    c.strokeStyle = css('--line'); c.beginPath(); c.moveTo(L, Y(g)); c.lineTo(L + pw, Y(g)); c.stroke();
    c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(g + ' g', L - 6, Y(g));
  }
  const curve = (env, key, color, dash, width) => {
    c.strokeStyle = color; c.setLineDash(dash); c.lineWidth = width; c.beginPath();
    let on = false;
    for (const e of env) { const t = e[key] ?? T1 * 2; if (t <= 0) continue; const px = X(t), py = Y(e.g); on ? c.lineTo(px, py) : c.moveTo(px, py); on = true; }
    c.stroke(); c.setLineDash([]);
  };
  const fill = (env, key, color) => {
    const pts = env.filter(e => (e[key] ?? T1) > 0);
    c.fillStyle = color; c.beginPath(); c.moveTo(X(T0), Y(GA)); c.lineTo(X(T0), Y(pts[pts.length - 1].g));
    for (const e of pts.reverse()) c.lineTo(X(Math.max(T0, e[key] ?? T1)), Y(e.g));
    c.lineTo(X(T1), Y(GA)); c.closePath(); c.fill();
  };
  fill(ui.env, 'operate', 'rgba(127,211,155,0.13)');
  if (ui.mods.size || equip() !== 'none') { curve(ui.nat, 'operate', css('--muted'), [], 1.5); }
  curve(ui.env, 'survive', css('--bad'), [2, 4], 1.5);
  curve(ui.env, 'conscious', css('--info'), [7, 4], 2);
  curve(ui.env, 'operate', css('--good'), [], 2.5);
  // measured human points and the two design targets
  const axis = ui.posture === 'couch' ? '+Gx' : '+Gz';
  for (const a of D.anchors) if (a.axis === axis && a.t_s) {
    c.fillStyle = css('--ink-strong'); c.beginPath(); c.arc(X(a.t_s), Y(a.g), /^(original|secondary)$/.test(a.checked) ? 4 : 3, 0, 7); c.fill();
    if (!/^(original|secondary)$/.test(a.checked)) { c.fillStyle = css('--bg'); c.beginPath(); c.arc(X(a.t_s), Y(a.g), 1.5, 0, 7); c.fill(); }
  }
  // how wide the answer is: the 5th to 95th percentile of lab/studies/human-sensitivity, for the two bodies it sampled
  const who = ui.mods.size === 0 && equip() === 'none' ? 'natural' : ui.mods.size === 7 && (ui.health ?? 1) === 1 ? 'stack' : null;
  if (who && D.bands) for (const [k, t] of [['60s', 60], ['10min', 600], ['1h', 3600], ['7d', 7 * 86400]]) {
    const b = D.bands[`${who}_${ui.posture}.op_${k}`]; if (!b) continue;
    const px = X(t); c.strokeStyle = css('--good'); c.lineWidth = 1.5; c.beginPath(); c.moveTo(px, Y(b.p05)); c.lineTo(px, Y(b.p95));
    c.moveTo(px - 5, Y(b.p05)); c.lineTo(px + 5, Y(b.p05)); c.moveTo(px - 5, Y(b.p95)); c.lineTo(px + 5, Y(b.p95)); c.stroke();
  }
  // what the ship is flown to: the doctrine of the FORTRESS ship studies as a staircase on the same axes
  if (D.regimes) {
    c.strokeStyle = css('--action'); c.lineWidth = 1.5; c.setLineDash([5, 3]); c.beginPath(); let t0 = T0;
    D.regimes.forEach((r, i) => { i ? c.lineTo(X(t0), Y(r.g)) : c.moveTo(X(t0), Y(r.g)); c.lineTo(X(r.t_s), Y(r.g)); t0 = r.t_s; }); c.stroke(); c.setLineDash([]);
    c.fillStyle = css('--action'); c.textAlign = 'left'; const r0 = D.regimes[0]; c.fillText(w > 520 ? 'what the ship is flown to' : 'ship', X(T0) + 6, Y(r0.g) - 9);
  }
  ui.geo = { L, T, pw, ph };
  if (ui.cross) {
    const { g, t, text } = ui.cross, px = X(t), py = Y(g);
    c.strokeStyle = css('--ink-strong'); c.lineWidth = 1; c.globalAlpha = 0.5; c.beginPath(); c.moveTo(px, T); c.lineTo(px, T + ph); c.moveTo(L, py); c.lineTo(L + pw, py); c.stroke(); c.globalAlpha = 1;
    c.font = '12px ' + css('--font'); const tw = c.measureText(text).width + 12, bx = clamp(px + 10, L, L + pw - tw), by = py < T + 30 ? py + 10 : py - 28;
    c.fillStyle = css('--bg'); c.globalAlpha = 0.92; c.fillRect(bx, by, tw, 20); c.globalAlpha = 1; c.fillStyle = css('--ink-strong'); c.textAlign = 'left'; c.fillText(text, bx + 6, by + 10);
  }
  for (const [g, t, l] of [[D.targets.sustained_g, D.targets.sustained_days * 86400, '3 g burn']]) {
    c.strokeStyle = css('--action'); c.lineWidth = 2; const px = X(t), py = Y(g);
    c.beginPath(); c.moveTo(px - 6, py); c.lineTo(px + 6, py); c.moveTo(px, py - 6); c.lineTo(px, py + 6); c.stroke();
    c.fillStyle = css('--action'); c.textAlign = px > L + pw - 90 ? 'right' : 'left'; c.fillText(l, px + (px > L + pw - 90 ? -10 : 10), py - 10);
  }
}

// each Burnmod fitted alone against the natural human and the full stack: the load that can be worked through for a minute and an hour
const singleCache = new Map();
function single() {
  const key = ui.posture; if (!singleCache.has(key)) {
    const row = mods => { const e = envelope(mods, ui.posture); return [longestG(e, 'operate', 60), longestG(e, 'operate', 3600)]; };
    singleCache.set(key, { nat: row([]), all: row(D.mod_order), one: D.mod_order.map(m => [m, row([m])]) });
  }
  const S = singleCache.get(key), d = (v, n) => v === null || n === null ? '' : Math.abs(v - n) < 0.05 ? ' <span class="meta">no change</span>' : ` <span class="meta">${v > n ? '+' : '−'}${Math.abs(v - n).toFixed(1)}</span>`;
  const tr = (l, r, ref) => `<tr><td>${l}</td><td class="num">${fmtG(r[0])} g${ref ? d(r[0], ref[0]) : ''}</td><td class="num">${fmtG(r[1])} g${ref ? d(r[1], ref[1]) : ''}</td></tr>`;
  $('#e-single-t').innerHTML = `<table><thead><tr><th>${ui.posture === 'couch' ? 'Lying down' : 'Upright'}</th><th>A minute</th><th>An hour</th></tr></thead><tbody>${tr('Natural human', S.nat)}`
    + S.one.map(([m, r]) => tr(D.mods[m].name, r, S.nat)).join('') + tr('All seven', S.all, S.nat)
    + '</tbody></table><p class="meta">The load that can still be worked through, each Burnmod fitted alone. A Burnmod alone often changes little, and some make another system work harder. The stack is worth more than the sum because each one removes the limit the last one exposed.</p>';
}
// the free load of this tab is a research centrifuge: say where it stands against what the ship is flown to
function rideWhat() {
  const g = +$('#r-g').value, R = D.regimes || [], cruise = R.length ? Math.ceil(R[R.length - 1].g * 10) / 10 : 1.5, top = R.length ? R[0].g : 10;
  const m = R.slice(0, -1).filter(r => r.g >= g).pop();
  $('#r-what').textContent = 'Research load, as in a centrifuge: not a Wayfarer flight. ' + (g <= cruise + 0.05 ? `The ship's cruise burns reach ${cruise.toFixed(1)} g.`
    : g > top ? `No Wayfarer configuration flies ${g.toFixed(1)} g: the doctrine ends at ${top} g for ${fmtT(R[0].t_s)}, and the cruise drive peaks at ${cruise.toFixed(1)} g.`
    : `The cruise drive peaks at ${cruise.toFixed(1)} g. The doctrine allows a load this high for at most ${fmtT(m.t_s)} (its ${m.g} g regime), and only in the surge regime (more reaction mass at the same jet power), a declared Fiction Delta. "Fly the ship" flies that.`);
}
const crossCache = new Map();
function crossAt(ev) {
  const G = ui.geo; if (ui.mode !== 'envelope' || !G) return;
  const box = $('#hg-view').getBoundingClientRect(), fx = (ev.clientX - box.left - G.L) / G.pw, fy = (ev.clientY - box.top - G.T) / G.ph;
  if (fx < 0 || fx > 1 || fy < 0 || fy > 1) { if (ui.cross) { ui.cross = null; draw(); } return; }
  const t = T0 * Math.pow(T1 / T0, fx), g = Math.round(10 * GA * Math.pow(GB / GA, 1 - fy)) / 10, key = `${modList().join()}|${ui.health ?? 1}|${ui.posture}|${equip()}|${g}`;
  if (!crossCache.has(key)) crossCache.set(key, hold(params(modList(), health()), g, D.postures[ui.posture].theta_deg, equip()));
  const h = crossCache.get(key), within = v => v === null || t <= v;
  const verdict = within(h.operate) ? 'can work' : within(h.conscious) ? 'awake, cannot work' : within(h.survive) ? 'unconscious, survives' : 'not survivable';
  // a measured human point under the pointer answers with its own record
  const axis = ui.posture === 'couch' ? '+Gx' : '+Gz', px = fx * G.pw, py = fy * G.ph;
  const near = D.anchors.find(m => m.axis === axis && m.t_s && Math.hypot(G.pw * Math.log(m.t_s / T0) / Math.log(T1 / T0) - px, G.ph * (1 - Math.log(m.g / GA) / Math.log(GB / GA)) - py) < 14);
  ui.cross = { g, t, text: `${g.toFixed(1)} g for ${fmtT(t)}: ${verdict}` };
  $('#e-cross').textContent = near ? `Measured in people, ${near.g} g for ${fmtT(near.t_s)}: ${near.what}. Source: ${near.source}${{original: ' (original report read)', secondary: ' (read in a review that prints it: ' + near.read + ')', search: ' (search excerpt only, not re-read)', recalled: ' (not re-read)'}[near.checked] || ''}.`
    : `${short()}, ${ui.posture === 'couch' ? 'lying down' : 'upright'}. ${ui.cross.text}.`; draw();
}

// the body: seven systems, coloured by how close each is to its limit
const PARTS = { neural: [0, -78, 11], breath: [0, -44, 15], heart: [5, -40, 6], vascular: [-14, -8, 7], web: [0, -14, 13], metabolic: [14, -8, 7], bone: [0, 40, 9] };
function body(c, cx, cy, sc, F, lying, fitted) {
  c.save(); c.translate(cx, cy); if (lying) c.rotate(-Math.PI / 2); c.scale(sc, sc);
  c.strokeStyle = css(ui.mode === 'story' ? '--muted' : '--line-strong'); c.lineWidth = 2 / sc; c.lineCap = 'round'; c.fillStyle = 'rgba(220,229,239,0.06)';
  c.beginPath(); c.arc(0, -78, 13, 0, 7); c.fill(); c.stroke();
  c.beginPath(); c.roundRect(-20, -62, 40, 66, 12); c.fill(); c.stroke();
  for (const sx of [-1, 1]) { c.beginPath(); c.moveTo(sx * 20, -54); c.lineTo(sx * 31, -6); c.moveTo(sx * 9, 4); c.lineTo(sx * 11, 84); c.stroke(); }
  for (const k of D.order) {
    const [x, y, r] = PARTS[k], f = clamp(F[k] ?? 0);
    c.fillStyle = f > 0.02 ? `rgba(255,${Math.round(190 - 110 * f)},${Math.round(120 - 60 * f)},${0.25 + 0.7 * f})` : 'rgba(154,169,186,0.18)';
    c.beginPath(); c.arc(x, y, r, 0, 7); c.fill();
    if (fitted.has(k)) { c.strokeStyle = css('--accent'); c.lineWidth = 2 / sc; c.stroke(); }
  }
  c.restore();
}

function draw() {
  const cv = $('#hg-view'), box = cv.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1);
  if (!box.width) return;
  if (cv.width !== Math.round(box.width * dpr) || cv.height !== Math.round(box.height * dpr)) { cv.width = Math.round(box.width * dpr); cv.height = Math.round(box.height * dpr); }
  const c = cv.getContext('2d'), w = box.width, h = box.height;
  c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, w, h);
  if (ui.mode === 'story') return drawStory(c, w, h);
  if (ui.mode === 'envelope') return chart(c, 0, w, h);
  if (ui.mode === 'ride' || ui.mode === 'ship') return drawRide(c, w, h);
  drawLive(c, w, h);
}

// ---- the steps of the page: one body, one push, one length of time -----------------------------------------------------------------------------
const STORY_S = 4, ONSET_SHARE = 0.25;                // seconds a push is shown for, however long it lasts, and the part of them in which it grows
const NAMES = { neural: 'Brain', breath: 'Lungs', heart: 'Heart', vascular: 'Blood vessels', web: 'Organs', metabolic: 'Muscles', bone: 'Bones' };
let story = null, storyZoom = 1, placeNames = () => {};
function tell({ g, lasting_s, lying = true, rebuilt = false }) {
  const fitted = new Set(rebuilt ? D.mod_order : []), p = params([...fitted]), th = D.postures[lying ? 'couch' : 'upright'].theta_deg;
  stopRun(); cancelAnimationFrame(ui.raf);
  story = { g, lying, fitted, s: newState(), share: 0, began: performance.now(), step: share => {
    for (const end = lasting_s * share, dt = lasting_s / 600; story.s.t < end - dt / 2;) step(p, story.s, Math.min(g, 1 + story.s.t), th, dt, 'none');
    story.share = share;
  } };
  ui.mode = 'story';
  if (ui.calm || !lasting_s) { story.step(1); draw(); } else tellOn(story);
}
function tellOn(told) {
  if (told !== story || ui.mode !== 'story') return;
  story.step(clamp((performance.now() - story.began) / 1000 / STORY_S)); draw();
  if (story.share < 1) ui.raf = requestAnimationFrame(() => tellOn(told));
}
const longest = (seconds, { lying = true, rebuilt = false } = {}) => longestG(envelope(rebuilt ? D.mod_order : [], lying ? 'couch' : 'upright', 'none'), 'operate', seconds);
function drawStory(c, w, h) {
  const { g, lying, fitted, s, share } = story, sc = storyZoom * (lying ? Math.min(w / 250, h / 190) : Math.min(w / 160, h / 270));
  const cx = w / 2, cy = lying ? h * 0.46 : h * 0.44, support = lying ? cy + 30 * sc : cy + 92 * sc, half = (lying ? 108 : 46) * sc;
  c.fillStyle = css('--surface-3'); c.beginPath(); c.roundRect(cx - half, support, 2 * half, 9 * sc, 4 * sc); c.fill();
  const push = 1 + (g - 1) * clamp(share / ONSET_SHARE), length = Math.min(h - support - 14 * sc, (8 + 5 * push) * sc), top = support + 13 * sc;
  c.strokeStyle = c.fillStyle = css('--action'); c.lineWidth = 3 * sc; c.lineCap = 'butt';
  for (let i = -2; i <= 2; i++) {
    const x = cx + i * half * 0.42;
    c.beginPath(); c.moveTo(x, top + length); c.lineTo(x, top + 6 * sc); c.stroke();
    c.beginPath(); c.moveTo(x, top); c.lineTo(x - 5 * sc, top + 8 * sc); c.lineTo(x + 5 * sc, top + 8 * sc); c.fill();
  }
  body(c, lying ? cx + 4 * sc : cx, cy, sc, s.F, lying, fitted);
  placeNames(Object.entries(NAMES).map(([part, name]) => { const [x, y] = PARTS[part]; return { name, x: lying ? cx + 4 * sc + y * sc : cx + x * sc, y: lying ? cy - x * sc : cy + y * sc }; }));
}

// ---- the ride: one acceleration run from the couch or the seat ----
function startRide() {
  const g = +$('#r-g').value, p = params(modList(), health()), th = D.postures[ui.posture].theta_deg;
  const cap = 4 * 3600, h = hold(p, g, th, equip()), end = Math.min(h.conscious ?? cap, cap);
  // the first seconds run in real time (onset, reflex, vision); a long hold is then compressed so that every run ends within half a minute
  ui.ride = { mode: 'ride', th, eq: equip(), p, s: newState(), g, r: null, over: null, last: performance.now(), end, cap, fast: Math.max(1, (end - 14) / 14), gNow: 1 };
  $('#r-card').hidden = true; $('#r-go').textContent = 'Restart'; scenario(`${short()} · ${g} g`);
  loop();
}
// one animation loop at a time: a restart replaces the running one, and a change of body or posture ends the run it would falsify
function loop() { cancelAnimationFrame(ui.raf); ui.raf = requestAnimationFrame(tick); }
function stopRun() {
  if (!ui.ride) return;
  cancelAnimationFrame(ui.raf); ui.ride = null;
  $('#r-go').textContent = 'Start the burn'; $('#s-go').textContent = 'Start the manoeuvre'; $('#r-tm').innerHTML = ''; $('#s-tm').innerHTML = ''; $('#r-card').hidden = true; $('#s-card').hidden = true;
}
function scenario(label) { if (window.wos && window.wos.scenario) window.wos.scenario({ label, class: 'SIM' }); }
function tick(now) {
  const R = ui.ride; if (!R || R.over || ui.mode !== R.mode) return;
  const th = R.th, real = Math.min(0.1, (now - R.last) / 1000); R.last = now;
  R.speed = R.s.t < (R.prof ? 6 : 14) ? 1 : R.fast;
  let dt = real * R.speed;
  const sub = Math.max(0.1, dt / 40);
  while (dt > 1e-6 && !R.over) {
    const d = Math.min(sub, dt); dt -= d;
    R.gNow = R.prof ? profG(R.prof, R.s.t) : Math.min(R.g, 1 + R.s.t);      // a flown profile, or one g per second onto the load
    R.r = step(R.p, R.s, R.gNow, th, d, R.eq);
    if (R.prof) {                                          // the ship flies on whatever happens to the crew
      const S = D.ship, F = R.gNow * K.G0 * S.mass_kg, a = (R.gNow - S.base_g) * K.G0;
      R.ship.v += a * d; R.ship.x += R.ship.v * d; R.ship.prop += Math.max(F / S.ve, F * F / (2 * S.jet_power_W)) * d; R.ship.F = F;
      R.minCap = Math.min(R.minCap, R.r.capability); if (!R.s.conscious && R.lost === null) R.lost = { t: R.s.t, cause: R.r.cause };
      if (R.s.t >= R.end) R.over = { cause: null, t: R.s.t };
    } else if (!R.s.conscious) R.over = { cause: R.r.cause, t: R.s.t };
    else if (R.s.t >= R.cap) R.over = { cause: null, t: R.s.t };
  }
  if (R.r) { telemetry(); draw(); }
  if (R.over) (R.prof ? endShip : endRide)(); else ui.raf = requestAnimationFrame(tick);
}
function telemetry() {
  const R = ui.ride, r = R.r, b = R.p.body;
  const row = (l, v, u, bad) => `<div class="tm${bad ? ' bad' : ''}"><span>${l}</span><b>${v}</b><i>${u}</i></div>`;
  if (R.prof) {
    const S = D.ship, x = R.ship, km = v => (Math.abs(v) >= 1e4 ? Math.round(v / 1e3).toLocaleString('en') : (v / 1e3).toFixed(1));
    const over = x.F / S.design_thrust_N;
    $('#s-tm').innerHTML = row('Load', R.gNow.toFixed(1), 'g') + row('Time', fmtT(R.s.t), R.speed > 1.5 ? `×${Math.round(R.speed)}` : '') + row('Phase', phase(R), '')
      + row('Speed gained', km(x.v), 'km/s') + row('Moved', km(x.x), 'km') + row('Reaction mass', (x.prop / 1e3).toFixed(x.prop < 1e5 ? 1 : 0), 't')
      + row("Today's thrust structure", over.toFixed(1), '× proof', over > 1) + row('Keel of the braced ship', Math.round(100 * R.gNow / S.proof_g), '% of proof')
      + row('Heart rate', Math.round(r.hr), 'per min', r.hr > 0.9 * b.hr_max) + row('Blood oxygen', Math.round(r.sat), '%', r.sat < b.sat_cog)
      + row('Pressure at the eye', Math.round(r.p_eye), 'mmHg', r.p_eye < b.p_greyout) + row('Can work', R.s.conscious ? Math.round(r.capability * 100) : 0, '%', !R.s.conscious || r.capability < K.OPERATE_CAP);
    return;
  }
  $('#r-tm').innerHTML = row('Load', R.gNow.toFixed(1), 'g') + row('Time', fmtT(R.s.t), R.speed > 1.5 ? `×${Math.round(R.speed)}` : '') + row('Heart rate', Math.round(r.hr), 'per min', r.hr > 0.9 * b.hr_max)
    + row('Breathing', Math.round(r.rr), 'per min', r.vc < 0.4) + row('Pressure at the eye', Math.round(r.p_eye), 'mmHg', r.p_eye < b.p_greyout)
    + row('Blood oxygen', Math.round(r.sat), '%', r.sat < b.sat_cog) + row('Brain reserve', Math.round(r.reserve * 100), '%', r.reserve < 0.5)
    + row('Can work', Math.round(r.capability * 100), '%', r.capability < K.OPERATE_CAP);
}
function endRide() {
  const R = ui.ride, card = $('#r-card'), k = R.over.cause;
  $('#r-go').textContent = 'Fly again';
  if (!k) {
    card.innerHTML = `<h3>Held ${R.g} g for ${fmtT(R.over.t)}</h3><p>No body system reached its limit in this run. Raise the load, or open <b>Living under load</b> for the days-long case.</p>`;
  } else {
    const ch0 = k === 'brain' ? (R.r.flow < R.p.body.q_crit ? (ui.mods.has('heart') ? (ui.mods.has('vascular') ? 'metabolic' : 'vascular') : 'heart') : (ui.mods.has('breath') ? 'metabolic' : 'breath')) : k, ch = ch0, M = D.mods[ch], have = ui.mods.has(ch);
    const lying = R.th > 45, perG = column(R.p.body, 1, R.th).toFixed(0), r = R.r, b = R.p.body;
    const starved = r.flow < b.q_crit ? 'flow' : r.sat < 90 ? 'oxygen' : 'both';      // which term of the brain's oxygen supply fell: blood flow, or the oxygen in it
    const what = k !== 'brain' ? `${D.channels[k].limit}. ${D.channels[k].basis}`
      : starved === 'flow' ? `${lying ? 'Lying down' : 'Upright'}, the blood column between heart and eye costs ${perG} mmHg for every g. At ${R.g} g that is ${Math.round(r.column)} mmHg, more than the heart could add: flow to the head fell to ${Math.round(r.flow * 100)} % and the brain used up its few seconds of stored oxygen.${lying ? '' : ' The retina, at the top of the column, went dark first.'}`
      : `${lying ? 'Lying down the blood still reached the head' : 'Blood still reached the head'} (flow ${Math.round(r.flow * 100)} %), but it carried too little oxygen: under ${R.g} g the weight of the chest closed part of the lungs and blood oxygen fell to ${Math.round(r.sat)} %. The brain's supply dropped below what it needs and its stored oxygen ran out.`;
    const title = k !== 'brain' ? D.channels[k].limit : starved === 'flow' ? 'The heart could not lift blood to the brain' : 'The blood reaching the brain carried too little oxygen';
    card.innerHTML = `<p class="eyebrow">${who()} · unconscious after ${fmtT(R.over.t)} at ${R.g} g</p><h3>${title}</h3><p>${what}</p>`
      + (have ? `<p><b>${M.name}</b> is already fitted and has reached its own limit here. This is the edge of the Burn Stack in this posture.</p>`
        : `<p class="eyebrow">What IGNITION builds · fiction</p><p><b>${M.name}</b> (${M.source}, about Y${M.year}). ${M.how}</p><p class="meta">Leans on: ${M.analogue} Price: ${M.cost}</p>
           <p><button class="button" id="r-fit" data-mod="${ch}">Fit ${M.name} and fly again</button></p>`);
  }
  card.hidden = false;
  const fit = $('#r-fit'); if (fit) fit.onclick = () => { setMod(fit.dataset.mod, true); startRide(); };
}
// ---- fly the ship: a manoeuvre of the FORTRESS doctrine, the ship's numbers beside the body's ----
const phase = R => R.man.phases.find(q => R.s.t < q[0])[1];
function startShip() {
  const M = D.ship.manoeuvres[+$('#s-man').value], end = M.profile[M.profile.length - 1][0];
  ui.ride = { mode: 'ship', th: D.postures[ui.posture].theta_deg, eq: equip(), p: params(modList(), health()), s: newState(), g: M.g, prof: M.profile, man: M, r: null, over: null, last: performance.now(), end, cap: end,
    fast: Math.max(1, (end - 6) / 20), gNow: M.profile[0][1], ship: { v: 0, x: 0, prop: 0, F: 0 }, minCap: 1, lost: null };
  $('#s-card').hidden = true; $('#s-go').textContent = 'Restart'; scenario(`${short()} · ${M.g} g`);
  loop();
}
function endShip() {
  const R = ui.ride, M = R.man, x = R.ship, card = $('#s-card'), lying = ui.posture === 'couch', full = ui.mods.size === D.mod_order.length;
  const flown = `The ship gained ${(x.v / 1e3).toFixed(1)} km/s, moved ${Math.round(x.x / 1e3).toLocaleString('en')} km off its cruise track and spent ${Math.round(x.prop / 1e3)} t of reaction mass. ${M.note}`;
  let head, text;
  if (R.lost) { head = 'The ship flew the manoeuvre without its crew'; text = `${who()}, ${lying ? 'on the couch' : 'upright'}: unconscious ${fmtT(R.lost.t)} into the run. Nobody was in control when the load peaked.`; }
  else if (R.minCap < K.OPERATE_CAP) { head = 'Awake, but unable to act'; text = `${who()}, ${lying ? 'on the couch' : 'upright'}: conscious throughout, but the ability to work fell to ${Math.round(R.minCap * 100)} %. The crew were passengers at the moment that mattered.`; }
  else { head = 'The crew stayed in control'; text = `${who()}, ${lying ? 'on the couch' : 'upright'}: the ability to work never fell below ${Math.round(R.minCap * 100)} %.`; }
  const ok = !R.lost && R.minCap >= K.OPERATE_CAP;
  card.innerHTML = `<p class="eyebrow">${M.name}</p><h3>${head}</h3><p>${text}</p><p>${flown}</p>`
    + (ok ? '' : `<p>${!lying ? '<button class="button" id="s-couch">Take the couch and fly again</button> ' : ''}${full ? '' : '<button class="button" id="s-fit">Fit the full Burn Stack and fly again</button>'}</p>`)
    + (ok && !full ? '<p class="meta">Try the 10 g emergency, or fly this one standing.</p>' : '');
  card.hidden = false; $('#s-go').textContent = 'Fly again';
  const f = $('#s-fit'); if (f) f.onclick = () => { $('#stack-all').click(); startShip(); };
  const c = $('#s-couch'); if (c) c.onclick = () => { $('[data-posture="couch"]').click(); startShip(); };
}
function drawRide(c, w, h) {
  const R = ui.ride, r = R && R.r, lying = ui.posture === 'couch';
  // the view from the station: a horizon of instruments; what the eye and brain still deliver decides how much of it is seen
  const vw = Math.min(w * 0.62, w - 150), cx = vw / 2, cy = h / 2;
  c.fillStyle = '#0B121B'; c.fillRect(0, 0, vw, h);
  c.strokeStyle = css('--line-strong'); c.lineWidth = 1;
  for (let i = 0; i < 9; i++) { const x = vw * (i + 0.5) / 9; c.strokeRect(x - vw / 22, h * 0.62, vw / 11, h * 0.2); }
  c.fillStyle = css('--info'); c.font = `600 ${Math.max(28, h * 0.16)}px ${css('--mono')}`; c.textAlign = 'center'; c.textBaseline = 'middle';
  c.fillText(R ? R.gNow.toFixed(1) + ' g' : '1.0 g', cx, h * 0.34);
  c.font = '13px ' + css('--font'); c.fillStyle = css('--muted'); c.fillText(R ? (R.over ? (R.over.cause ? 'Unconscious' : 'Run complete') : !R.s.conscious ? 'Unconscious' : R.prof ? phase(R) : 'Hold the load') : ui.mode === 'ship' ? 'Choose a manoeuvre and start' : 'Choose a load and start', cx, h * 0.34 + Math.max(28, h * 0.16) * 0.8);
  if (r) {
    const vis = ui.calm ? 1 : r.vision, dim = R.s.conscious ? 1 - clamp(r.think * 1.4) : 1;
    if (vis < 1) {                                          // the field closes from the edge inward: the retina's rim loses its blood first
      const rad = Math.hypot(cx, cy), g = c.createRadialGradient(cx, cy, rad * Math.max(0.02, vis * 0.95), cx, cy, rad * Math.max(0.06, vis * 0.95 + 0.25));
      g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.97)'); c.fillStyle = g; c.fillRect(0, 0, vw, h);
      c.fillStyle = `rgba(120,120,120,${0.35 * (1 - vis)})`; c.fillRect(0, 0, vw, h);
    }
    if (!ui.calm && dim > 0) { c.fillStyle = `rgba(0,0,0,${0.9 * dim})`; c.fillRect(0, 0, vw, h); }
    if (ui.calm) {                                          // calm display: the same state as two plain bars
      const bar = (y, l, v, col) => { c.fillStyle = css('--line'); c.fillRect(20, y, vw - 40, 10); c.fillStyle = col; c.fillRect(20, y, (vw - 40) * v, 10); c.fillStyle = css('--ink'); c.textAlign = 'left'; c.fillText(l, 20, y - 10); };
      bar(h * 0.88, 'Field of view', r.vision, css('--info')); bar(h * 0.95, 'Thinking', r.think, css('--good'));
    }
  }
  c.strokeStyle = css('--line-strong'); c.strokeRect(0.5, 0.5, vw - 1, h - 1);
  const bx = vw + (w - vw) / 2, sc = lying ? Math.min((w - vw) / 200, h / 120) : Math.min((w - vw) / 110, h / 230);
  body(c, lying ? bx + 4 * sc : bx, lying ? h * 0.5 : h * 0.55, sc, R ? R.s.F : {}, lying, ui.mods);
  c.fillStyle = css('--muted'); c.font = '12px ' + css('--font'); c.textAlign = 'center';
  c.fillText(lying ? 'Thrust pushes through the chest' : 'Thrust pushes down the spine', bx, h - 14);
  if (r && r.worst_channel && r.worst > 0.05) { c.fillStyle = css('--bad'); c.fillText(`${D.mods[r.worst_channel].name === 'Deep Blood' ? 'Metabolism' : r.worst_channel[0].toUpperCase() + r.worst_channel.slice(1)} ${Math.round(r.worst * 100)} %`, bx, 16); }
}

// ---- living under load ----
function live() {
  const g = +$('#l-g').value, up = +$('#l-up').value, days = D.targets.sustained_days;
  $('#l-g-o').textContent = g.toFixed(1) + ' g'; $('#l-up-o').textContent = `${up} h upright, ${24 - up} h lying`;
  const nat = duty([], g, up, days), cur = duty(modList(), g, up, days);
  ui.live = { g, up, nat, cur };
  const line = (n, d) => `<p><b>${n}:</b> ${d.ends_day === null ? `lives through all ${days} days; the most loaded system (${d.channel ? D.channels[d.channel].limit.toLowerCase() : 'none'}) peaks at ${Math.round(d.peak * 100)} % of its limit` : `stops after ${fmtT(d.ends_day * 86400)}: ${D.channels[d.channel].limit.toLowerCase()}`}.</p>`;
  $('#l-read').innerHTML = line('Natural human', nat) + (ui.mods.size ? line(who(), cur) : '<p class="meta">Fit Burnmods above to compare.</p>');
  scenario(`${short()} · ${g.toFixed(1)} g`); draw();
}
function drawLive(c, w, h) {
  const L = ui.live; if (!L) return;
  const p = params(modList(), health()), s = newState(), days = D.targets.sustained_days, dt = 120, n = Math.floor(days * 86400 / dt);
  const X = t => 46 + (w - 58) * t / (days * 86400), Y = f => 14 + (h - 44) * (1 - clamp(f, 0, 1.05) / 1.05);
  c.font = '12px ' + css('--font'); c.textBaseline = 'middle';
  for (let d = 0; d <= days; d++) { c.strokeStyle = css('--line'); c.beginPath(); c.moveTo(X(d * 86400), 14); c.lineTo(X(d * 86400), h - 30); c.stroke(); c.fillStyle = css('--muted'); c.textAlign = 'center'; c.fillText('day ' + d, X(d * 86400), h - 16); }
  c.strokeStyle = css('--bad'); c.setLineDash([6, 4]); c.beginPath(); c.moveTo(46, Y(1)); c.lineTo(w - 12, Y(1)); c.stroke(); c.setLineDash([]);
  c.fillStyle = css('--bad'); c.textAlign = 'left'; c.fillText('limit', 6, Y(1));
  const cols = ['--info', '--bad', '--accent', '--good', '--ink-strong', '--action', '--accent-2'], path = {};
  for (const k of D.order) path[k] = [];
  for (let i = 0; i < n && s.conscious; i++) {
    step(p, s, L.g, (i * dt) % 86400 < L.up * 3600 ? 0 : 90, dt);
    if (i % 6 === 0) for (const k of D.order) path[k].push([s.t, s.F[k]]);
  }
  let row = 0;
  D.order.forEach((k, i) => {
    if (!path[k].some(q => q[1] > 0.005)) return;
    c.strokeStyle = css(cols[i]); c.lineWidth = 2; c.beginPath(); path[k].forEach(([t, f], j) => (j ? c.lineTo(X(t), Y(f)) : c.moveTo(X(t), Y(f)))); c.stroke();
    c.fillStyle = css(cols[i]); c.textAlign = 'left'; c.fillText(k === 'metabolic' ? 'metabolism' : k === 'web' ? 'organs and skin' : k === 'neural' ? 'brain and senses' : k, 56, Y(1) + 18 + 16 * row++);
  });
  if (!row) { c.fillStyle = css('--muted'); c.textAlign = 'left'; c.fillText('No body system is loaded past its threshold.', 56, Y(1) + 18); }
}

function setMod(m, on) {
  if (ui.mode === 'story') ui.mode = 'envelope';
  stopRun(); on ? ui.mods.add(m) : ui.mods.delete(m);
  $$('#mods input').forEach(i => { i.checked = ui.mods.has(i.value); });
  $('#stack-n').textContent = who(); recompute(); if (ui.mode === 'live') live();
}
function setMode(m) {
  if (ui.ride && ui.ride.mode !== m) stopRun(); ui.mode = m;
  $('.ign').dataset.mode = m;
  $$('.ign-modes button').forEach(b => b.setAttribute('aria-selected', String(b.dataset.mode === m)));
  if (m === 'live') live(); else if (m === 'envelope') scenario(who());
  draw();
}

async function boot() {
  D = init(await (await fetch(DATA)).json()); K = D.const;
  $('#stage').classList.add('live');
  $$('.ign-modes button').forEach(b => { b.onclick = () => setMode(b.dataset.mode); });
  $$('#mods input').forEach(i => { i.onchange = () => setMod(i.value, i.checked); });
  $$('[data-posture]').forEach(b => { b.onclick = () => { stopRun(); ui.posture = b.dataset.posture; $$('[data-posture]').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    $('#equip-row').hidden = ui.posture !== 'upright'; recompute(); if (ui.mode === 'live') live(); }; });
  $('#equip').onchange = e => { stopRun(); ui.equipment = e.target.checked ? 'gsuit' : 'none'; recompute(); };
  $('#calm').checked = ui.calm; $('#calm').onchange = e => { ui.calm = e.target.checked; draw(); };
  $('#health').oninput = e => { stopRun(); ui.health = +e.target.value / 100; $('#health-o').textContent = `${e.target.value} %`; crossCache.clear(); recompute(); };
  $('#stack-all').onclick = () => { D.mod_order.forEach(m => ui.mods.add(m)); setMod(D.mod_order[0], true); };
  $('#stack-none').onclick = () => { ui.mods.clear(); setMod(D.mod_order[0], false); };
  $('#stack-next').onclick = () => { const m = D.mod_order.find(x => !ui.mods.has(x)); if (m) setMod(m, true); };
  $('#r-g').oninput = e => { $('#r-g-o').textContent = (+e.target.value).toFixed(1) + ' g'; rideWhat(); };
  $('#r-go').onclick = startRide; $('#s-go').onclick = startShip;
  $('#l-g').oninput = live; $('#l-up').oninput = live;
  addEventListener('resize', draw);
  $('#e-single').addEventListener('toggle', () => { if ($('#e-single').open) single(); });
  const cv = $('#hg-view'); cv.addEventListener('pointermove', crossAt); cv.addEventListener('pointerdown', crossAt); cv.addEventListener('pointerleave', () => { if (ui.cross) { ui.cross = null; draw(); } });
  $('#r-g-o').textContent = (+$('#r-g').value).toFixed(1) + ' g'; rideWhat();
  recompute();
  window.__humang = { ready: true, tell, longest, named: place => { placeNames = place; }, look: zoom => { storyZoom = zoom; draw(); },
    leaveSteps: () => { if (ui.mode === 'story') setMode('envelope'); }, data: D, params, hold, step, newState, duty, envelope, longestG, ui, setMod, setMode, startRide, startShip, runProfile };
  if (location.hash === '#stack') $('#stack-all').click();
}
boot();
