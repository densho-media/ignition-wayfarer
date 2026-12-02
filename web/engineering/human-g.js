// Engineering · Human limits (engineering/human-g/): the acceleration envelope of the natural human and of the Burn Stack.
// This script mirrors lab/studies/human-acceleration/model.py (params, step, hold, duty). Every parameter comes from human_g.json,
// which also carries check points; tools/web_check.py compares the two. Drawn on one 2D canvas: no model file, no WebGL.
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const KEEP_MAX = ['motor_g0', 'motor_g1', 'acute_g'];
const DATA = 'human_g.json';                        // written by tools/story_human.py next to the page (engineering/human-g/)
let D, K;

// ---- the model (mirror of model.py) ----
function params(mods = [], health = {}) {
  const body = { ...D.body }, ch = {};
  for (const k of D.order) ch[k] = { ...D.channels[k] };
  mods = D.mod_order.filter(m => mods.includes(m));
  for (const m of mods) {
    const h = clamp(health[m] ?? 1), M = D.mods[m];
    for (const [k, v] of Object.entries(M.set))
      body[k] = KEEP_MAX.includes(k) ? Math.max(body[k], D.body[k] + (v - D.body[k]) * h) : body[k] + (v - body[k]) * h;
    const c = ch[M.channel];
    for (const [k, v] of Object.entries(M.ch))
      c[k] = k === 'A' ? Math.exp(Math.log(c[k]) + (Math.log(v) - Math.log(c[k])) * h) : c[k] + (v - c[k]) * h;
  }
  const gain = {};
  for (const k of D.order) gain[k] = 1;
  for (const cp of D.couplings) if (mods.includes(cp.has) && !mods.includes(cp.lacks)) gain[cp.channel] *= cp.gain;
  const extra = D.metabolic_load * mods.filter(m => m !== 'metabolic').length * (mods.includes('metabolic') ? 0.25 : 1);
  return { body, ch, gain, meta_extra: extra, mods };
}
function newState() {
  const F = {};
  for (const k of D.order) F[k] = 0;
  return { t: 0, baro: 0, pool: 0, reserve: 1, sat: D.body.sat_rest, effort: 0, conscious: true, alive: true, F };
}
function column(body, g, thetaDeg) {
  const th = thetaDeg * Math.PI / 180;
  return K.RHO_BLOOD * K.G0 * g * (body.h_heart_eye_m * Math.cos(th) + body.h_heart_eye_ap_m * Math.sin(th)) / K.MMHG;
}
function step(p, s, g, thetaDeg, dt, equipment = 'none') {
  const b = p.body, eq = D.equipment[equipment], th = thetaDeg * Math.PI / 180;
  const gz = g * Math.cos(th), gx = g * Math.sin(th);
  const col = column(b, g, thetaDeg), need = Math.max(0, col - column(b, 1, 0));
  const poolK = b.pool_k > (eq.pool_k ?? 0) ? (eq.pool_k ?? b.pool_k) : b.pool_k;
  s.baro += (Math.min(b.baro_max, need) - s.baro) * Math.min(1, dt / b.baro_tau_s);
  s.pool += (poolK * Math.max(0, gz - 1) - s.pool) * Math.min(1, dt / b.pool_tau_s);
  const passive = (eq.passive ?? 0) * clamp(gz - 1);
  let strain = 0;
  if (eq.strain_max !== undefined) {
    const want = Math.max(0, need - s.baro - passive + 10);
    const u = Math.min(1, want / eq.strain_max) * (1 - s.effort);
    strain = u * eq.strain_max;
    s.effort = clamp(s.effort + (Math.pow(u, 2.5) / eq.strain_s - (1 - u) * s.effort / eq.strain_recover_s) * dt);
  }
  const fp = 1 / (1 + s.pool);
  const mapH = (b.map_rest + s.baro) * fp + passive + strain;
  const pVis = mapH + b.pulse_half * fp - col;
  const cpp = mapH - col + Math.min(col, b.siphon_max);
  const flow = clamp(cpp / b.cpp_full);
  const gCh = Math.hypot(gx, 0.5 * gz);
  const vc = clamp(1 - (gCh - 1) / b.vc_k);
  const satSS = vc > 0.02 ? Math.max(20, b.sat_rest - b.sat_a * p.gain.breath * Math.pow(Math.max(0, gCh - 1), b.sat_n)) : 20;
  s.sat += (satSS - s.sat) * Math.min(1, dt / b.sat_tau_s);
  const supply = flow * Math.min(1, s.sat / 90);
  if (supply >= b.q_crit) s.reserve = Math.min(1, s.reserve + dt / b.reserve_recover_s);
  else s.reserve -= (b.q_crit - supply) / b.q_crit * dt / b.reserve_s;
  let worst = 0, worstK = null;
  for (const k of D.order) {
    const c = p.ch[k];
    let ge = g > 1 ? 1 + (g - 1) * (c.wx * Math.sin(th) + c.wz * Math.cos(th)) : g;
    ge = (ge > 1 ? 1 + (ge - 1) * p.gain[k] : ge) + (k === 'metabolic' ? p.meta_extra : 0);
    if (ge > c.g0) s.F[k] += dt * Math.pow(ge - c.g0, c.n) / c.A;
    else s.F[k] = Math.max(0, s.F[k] - dt / c.recover_s * (1 - ge / c.g0));
    if (s.F[k] > worst) { worst = s.F[k]; worstK = k; }
  }
  const vision = clamp((pVis - b.p_blackout) / (b.p_greyout - b.p_blackout));
  const think = clamp(s.reserve * 2) * clamp((s.sat - b.sat_loc) / (b.sat_cog - b.sat_loc));
  const motor = clamp(1 - (g - b.motor_g0) / (b.motor_g1 - b.motor_g0));
  const capability = Math.min(vision, think, 0.35 + 0.65 * motor) * Math.max(0, 1 - 0.5 * worst);
  const drive = Math.max(s.baro / b.baro_max, Math.min(1, s.pool * 4), Math.min(1, (b.sat_rest - s.sat) / 25), Math.min(1, worst), strain / 90);
  let cause = null;
  if (s.conscious && (s.reserve <= 0 || s.sat <= b.sat_loc || worst >= 1)) {
    s.conscious = false;
    cause = s.reserve <= 0 ? 'brain' : s.sat <= b.sat_loc ? 'breath' : worstK;
  }
  if (s.alive && (worst >= K.SURVIVAL_F || g > b.acute_g * 1.5)) s.alive = false;
  s.t += dt;
  return { gz, gx, column: col, map: mapH, p_eye: pVis, cpp, flow, sat: s.sat, vc,
    hr: g > 1 ? b.hr_rest + (b.hr_max - b.hr_rest) * Math.min(1, 0.15 * (g - 1) / 2 + 0.85 * drive) : b.hr_rest,
    rr: b.rr_rest + 3.2 * Math.max(0, gCh - 1) * (vc > 0.02 ? 1 : 0), vision, think, motor, capability, reserve: Math.max(0, s.reserve),
    worst, worst_channel: worstK, cause, injury: g > b.acute_g };
}
function hold(p, g, thetaDeg, equipment = 'none', onset = 1) {
  const s = newState();
  let tOp = null, tLoc = null, tDie = null, cause = null, r = null;
  const n = Math.round(K.FAST_S / K.FAST_DT);
  for (let i = 0; i < n; i++) {
    r = step(p, s, Math.min(g, 1 + onset * i * K.FAST_DT), thetaDeg, K.FAST_DT, equipment);
    if (tOp === null && r.capability < K.OPERATE_CAP) tOp = s.t;
    if (tLoc === null && !s.conscious) { tLoc = s.t; cause = r.cause; if (tOp === null) tOp = tLoc; }
    if (tDie === null && !s.alive) tDie = s.t;
    if (tLoc !== null && tDie !== null) break;
  }
  if (r.injury && tOp === null) tOp = 0;
  if (tLoc === null || tDie === null || tOp === null) {
    const F0 = { ...s.F };
    step(p, s, g, thetaDeg, K.FAST_DT, equipment);
    const base = Math.min(r.vision, r.think, 0.35 + 0.65 * r.motor);
    const reach = level => {
      let best = null;
      for (const k of D.order) {
        const rate = (s.F[k] - F0[k]) / K.FAST_DT;
        if (rate > 1e-15) { const t = s.t + Math.max(0, level - s.F[k]) / rate; if (!best || t < best[0]) best = [t, k]; }
      }
      return best;
    };
    if (tLoc === null && reach(1)) [tLoc, cause] = reach(1);
    if (tDie === null && reach(K.SURVIVAL_F)) tDie = reach(K.SURVIVAL_F)[0];
    if (tOp === null && base > K.OPERATE_CAP && reach(2 * (1 - K.OPERATE_CAP / base))) tOp = reach(2 * (1 - K.OPERATE_CAP / base))[0];
  }
  const lim = 60 * 86400, cut = t => (t === null || t > lim ? null : Math.round(t * 100) / 100);
  return { g, operate: cut(tOp), conscious: cut(tLoc), survive: cut(tDie), cause: cut(tLoc) !== null ? cause : null };
}
const envelope = (mods, posture, equipment = 'none') => { const p = params(mods); return D.g_grid.map(g => hold(p, g, D.postures[posture].theta_deg, equipment)); };
function longestG(env, key, seconds) {
  let best = null;
  for (let i = 0; i + 1 < env.length; i++) {
    const a = env[i], b = env[i + 1], ta = a[key] ?? 1e12, tb = b[key] ?? 1e12;
    if (ta >= seconds) {
      best = a.g;
      if (tb < seconds && tb > 0) best = a.g * Math.pow(b.g / a.g, (Math.log(ta) - Math.log(seconds)) / (Math.log(ta) - Math.log(tb)));
    }
  }
  return best;
}
function duty(mods, g, uprightH, days, dt = 60) {
  const p = params(mods), s = newState();
  let peak = 0, peakK = null;
  const n = Math.floor(days * 86400 / dt);
  for (let i = 0; i < n; i++) {
    const r = step(p, s, g, (i * dt) % 86400 < uprightH * 3600 ? 0 : 90, dt);
    if (r.worst > peak) { peak = r.worst; peakK = r.worst_channel; }
    if (!s.conscious) return { ends_day: s.t / 86400, peak, channel: peakK };
  }
  return { ends_day: null, peak, channel: peakK };
}

// ---- the page ----
const ui = { mode: 'envelope', posture: 'couch', mods: new Set(), equipment: 'none', calm: matchMedia('(prefers-reduced-motion: reduce)').matches,
  ride: null, env: null, nat: null };
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const fmtT = t => t === null ? 'no limit in 60 days' : t < 90 ? `${t < 10 ? t.toFixed(1) : Math.round(t)} s` : t < 5400 ? `${Math.round(t / 60)} min` : t < 172800 ? `${(t / 3600).toFixed(1)} h` : `${(t / 86400).toFixed(1)} days`;
const fmtG = g => g === null ? 'below 1.25' : g >= 39 ? 'over 40' : g.toFixed(g < 10 ? 1 : 0);
const modList = () => D.mod_order.filter(m => ui.mods.has(m));
const equip = () => (ui.posture === 'upright' ? ui.equipment : 'none');
const short = () => (ui.mods.size === 0 ? 'Natural' : `Stack ${ui.mods.size}/7`);
const who = () => (ui.mods.size === 0 ? 'Natural human' : ui.mods.size === 7 ? 'Full Burn Stack' : `${ui.mods.size} of 7 Burnmods`);

function recompute() {
  ui.env = envelope(modList(), ui.posture, equip());
  ui.nat = D.envelopes[`${ui.posture}:0`];
  const e = ui.env, day = 86400;
  const rows = [['One minute', 60], ['One hour', 3600], ['One day', day], [`${D.targets.sustained_days} days (the First Ignition burn)`, D.targets.sustained_days * day]];
  $('#e-read').innerHTML = `<h3>${who()}, ${ui.posture === 'couch' ? 'lying down' : 'upright'}</h3><table><thead><tr><th>Held for</th><th>Works</th><th>Conscious</th></tr></thead><tbody>`
    + rows.map(([l, t]) => `<tr><td>${l}</td><td class="num">${fmtG(longestG(e, 'operate', t))} G</td><td class="num">${fmtG(longestG(e, 'conscious', t))} G</td></tr>`).join('')
    + '</tbody></table>' + [3, 10].map(g => { const h = hold(params(modList()), g, D.postures[ui.posture].theta_deg, equip());
      return `<p class="meta">At ${g} G: works for ${fmtT(h.operate)}; ${h.cause ? `stopped by <b>${h.cause === 'brain' ? 'the brain running out of oxygen' : D.channels[h.cause].limit.toLowerCase()}</b>` : 'no body system reaches its limit'}.</p>`; }).join('');
  const lost = D.couplings.filter(c => ui.mods.has(c.has) && !ui.mods.has(c.lacks));
  $('#e-warn').innerHTML = lost.map(c => `<li><b>${D.mods[c.has].name}</b> without <b>${D.mods[c.lacks].name}</b>: ${c.why.toLowerCase()}.</li>`).join('');
  $('#e-warn').hidden = !lost.length;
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
    c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(g + ' G', L - 6, Y(g));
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
    c.fillStyle = css('--ink-strong'); c.beginPath(); c.arc(X(a.t_s), Y(a.g), a.checked === 'search' ? 4 : 3, 0, 7); c.fill();
    if (a.checked !== 'search') { c.fillStyle = css('--bg'); c.beginPath(); c.arc(X(a.t_s), Y(a.g), 1.5, 0, 7); c.fill(); }
  }
  for (const [g, t, l] of [[D.targets.sustained_g, D.targets.sustained_days * 86400, '3 G burn'], [D.targets.emergency_g, D.targets.emergency_s, '10 G emergency']]) {
    c.strokeStyle = css('--action'); c.lineWidth = 2; const px = X(t), py = Y(g);
    c.beginPath(); c.moveTo(px - 6, py); c.lineTo(px + 6, py); c.moveTo(px, py - 6); c.lineTo(px, py + 6); c.stroke();
    c.fillStyle = css('--action'); c.textAlign = px > L + pw - 90 ? 'right' : 'left'; c.fillText(l, px + (px > L + pw - 90 ? -10 : 10), py - 10);
  }
}

// the body: seven systems, coloured by how close each is to its limit
const PARTS = { neural: [0, -78, 11], breath: [0, -44, 15], heart: [5, -40, 6], vascular: [-14, -8, 7], web: [0, -14, 13], metabolic: [14, -8, 7], bone: [0, 40, 9] };
function body(c, cx, cy, sc, F, lying, fitted) {
  c.save(); c.translate(cx, cy); if (lying) c.rotate(-Math.PI / 2); c.scale(sc, sc);
  c.strokeStyle = css('--line-strong'); c.lineWidth = 2 / sc; c.lineCap = 'round'; c.fillStyle = 'rgba(220,229,239,0.06)';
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
  if (cv.width !== Math.round(box.width * dpr)) { cv.width = Math.round(box.width * dpr); cv.height = Math.round(box.height * dpr); }
  const c = cv.getContext('2d'), w = box.width, h = box.height;
  c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, w, h);
  if (ui.mode === 'envelope') return chart(c, 0, w, h);
  if (ui.mode === 'ride') return drawRide(c, w, h);
  drawLive(c, w, h);
}

// ---- the ride: one acceleration run from the couch or the seat ----
function startRide() {
  const g = +$('#r-g').value, p = params(modList()), th = D.postures[ui.posture].theta_deg;
  const cap = 4 * 3600, h = hold(p, g, th, equip()), end = Math.min(h.conscious ?? cap, cap);
  // the first seconds run in real time (onset, reflex, vision); a long hold is then compressed so that every run ends within half a minute
  ui.ride = { p, s: newState(), g, r: null, over: null, last: performance.now(), end, cap, fast: Math.max(1, (end - 14) / 14), gNow: 1 };
  $('#r-card').hidden = true; $('#r-go').textContent = 'Restart'; scenario(`${short()} · ${g} G`);
  requestAnimationFrame(tick);
}
function scenario(label) { if (window.wos && window.wos.scenario) window.wos.scenario({ label, class: 'SIM' }); }
function tick(now) {
  const R = ui.ride; if (!R || R.over || ui.mode !== 'ride') return;
  const real = Math.min(0.1, (now - R.last) / 1000); R.last = now;
  R.speed = R.s.t < 14 ? 1 : R.fast;
  let dt = real * R.speed;
  const th = D.postures[ui.posture].theta_deg, sub = Math.max(0.1, dt / 40);
  while (dt > 1e-6 && !R.over) {
    const d = Math.min(sub, dt); dt -= d;
    R.gNow = Math.min(R.g, 1 + R.s.t);                     // one G per second onto the load
    R.r = step(R.p, R.s, R.gNow, th, d, equip());
    if (!R.s.conscious) R.over = { cause: R.r.cause, t: R.s.t };
    else if (R.s.t >= R.cap) R.over = { cause: null, t: R.s.t };
  }
  telemetry(); draw();
  if (R.over) endRide(); else requestAnimationFrame(tick);
}
function telemetry() {
  const R = ui.ride, r = R.r, b = R.p.body;
  const row = (l, v, u, bad) => `<div class="tm${bad ? ' bad' : ''}"><span>${l}</span><b>${v}</b><i>${u}</i></div>`;
  $('#r-tm').innerHTML = row('Load', R.gNow.toFixed(1), 'G') + row('Time', fmtT(R.s.t), R.speed > 1.5 ? `×${Math.round(R.speed)}` : '') + row('Heart rate', Math.round(r.hr), 'per min', r.hr > 0.9 * b.hr_max)
    + row('Breathing', Math.round(r.rr), 'per min', r.vc < 0.4) + row('Pressure at the eye', Math.round(r.p_eye), 'mmHg', r.p_eye < b.p_greyout)
    + row('Blood oxygen', Math.round(r.sat), '%', r.sat < b.sat_cog) + row('Brain reserve', Math.round(r.reserve * 100), '%', r.reserve < 0.5)
    + row('Can work', Math.round(r.capability * 100), '%', r.capability < K.OPERATE_CAP);
}
function endRide() {
  const R = ui.ride, card = $('#r-card'), k = R.over.cause;
  $('#r-go').textContent = 'Fly again';
  if (!k) {
    card.innerHTML = `<h3>Held ${R.g} G for ${fmtT(R.over.t)}</h3><p>No body system reached its limit in this run. Raise the load, or open <b>Living under load</b> for the days-long case.</p>`;
  } else {
    const ch = k === 'brain' ? (ui.mods.has('heart') ? (ui.mods.has('vascular') ? 'metabolic' : 'vascular') : 'heart') : k, M = D.mods[ch], have = ui.mods.has(ch);
    const what = k === 'brain' ? `The blood column between heart and eye costs ${column(R.p.body, 1, 0).toFixed(0)} mmHg for every G. At ${R.g} G upright the heart could not lift blood to the head, the retina went dark first, and the brain used up its ${R.p.body.reserve_s.toFixed(0)} seconds of stored oxygen.`
      : `${D.channels[k].limit}. ${D.channels[k].basis}`;
    card.innerHTML = `<p class="eyebrow">${who()} · unconscious after ${fmtT(R.over.t)} at ${R.g} G</p><h3>${k === 'brain' ? 'The brain ran out of blood' : D.channels[k].limit}</h3><p>${what}</p>`
      + (have ? `<p><b>${M.name}</b> is already fitted and has reached its own limit here. This is the edge of the Burn Stack in this posture.</p>`
        : `<p class="eyebrow">What IGNITION builds · fiction</p><p><b>${M.name}</b> (${M.source}, about Y${M.year}). ${M.how}</p><p class="meta">Leans on: ${M.analogue} Price: ${M.cost}</p>
           <p><button class="button" id="r-fit" data-mod="${ch}">Fit ${M.name} and fly again</button></p>`);
  }
  card.hidden = false;
  const fit = $('#r-fit'); if (fit) fit.onclick = () => { setMod(fit.dataset.mod, true); startRide(); };
}
function drawRide(c, w, h) {
  const R = ui.ride, r = R && R.r, lying = ui.posture === 'couch';
  // the view from the station: a horizon of instruments; what the eye and brain still deliver decides how much of it is seen
  const vw = Math.min(w * 0.62, w - 150), cx = vw / 2, cy = h / 2;
  c.fillStyle = '#0B121B'; c.fillRect(0, 0, vw, h);
  c.strokeStyle = css('--line-strong'); c.lineWidth = 1;
  for (let i = 0; i < 9; i++) { const x = vw * (i + 0.5) / 9; c.strokeRect(x - vw / 22, h * 0.62, vw / 11, h * 0.2); }
  c.fillStyle = css('--info'); c.font = `600 ${Math.max(28, h * 0.16)}px ${css('--mono')}`; c.textAlign = 'center'; c.textBaseline = 'middle';
  c.fillText(R ? R.gNow.toFixed(1) + ' G' : '1.0 G', cx, h * 0.34);
  c.font = '13px ' + css('--font'); c.fillStyle = css('--muted'); c.fillText(R ? (R.over ? (R.over.cause ? 'Unconscious' : 'Run complete') : 'Hold the load') : 'Choose a load and start', cx, h * 0.34 + Math.max(28, h * 0.16) * 0.8);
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
  $('#l-g-o').textContent = g.toFixed(1) + ' G'; $('#l-up-o').textContent = `${up} h upright, ${24 - up} h lying`;
  const nat = duty([], g, up, days), cur = duty(modList(), g, up, days);
  ui.live = { g, up, nat, cur };
  const line = (n, d) => `<p><b>${n}:</b> ${d.ends_day === null ? `lives through all ${days} days; the most loaded system (${d.channel ? D.channels[d.channel].limit.toLowerCase() : 'none'}) peaks at ${Math.round(d.peak * 100)} % of its limit` : `stops after ${fmtT(d.ends_day * 86400)}: ${D.channels[d.channel].limit.toLowerCase()}`}.</p>`;
  $('#l-read').innerHTML = line('Natural human', nat) + (ui.mods.size ? line(who(), cur) : '<p class="meta">Fit Burnmods above to compare.</p>');
  scenario(`${short()} · ${g.toFixed(1)} G`); draw();
}
function drawLive(c, w, h) {
  const L = ui.live; if (!L) return;
  const p = params(modList()), s = newState(), days = D.targets.sustained_days, dt = 120, n = Math.floor(days * 86400 / dt);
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
  on ? ui.mods.add(m) : ui.mods.delete(m);
  $$('#mods input').forEach(i => { i.checked = ui.mods.has(i.value); });
  $('#stack-n').textContent = who(); recompute(); if (ui.mode === 'live') live();
}
function setMode(m) {
  ui.mode = m;
  $('.ign').dataset.mode = m;
  $$('.ign-modes button').forEach(b => b.setAttribute('aria-selected', String(b.dataset.mode === m)));
  if (m === 'live') live(); else if (m === 'envelope') scenario(who());
  draw();
}

async function boot() {
  D = await (await fetch(DATA)).json(); K = D.const;
  $('#stage').classList.add('live');
  $$('.ign-modes button').forEach(b => { b.onclick = () => setMode(b.dataset.mode); });
  $$('#mods input').forEach(i => { i.onchange = () => setMod(i.value, i.checked); });
  $$('[data-posture]').forEach(b => { b.onclick = () => { ui.posture = b.dataset.posture; $$('[data-posture]').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    $('#equip-row').hidden = ui.posture !== 'upright'; recompute(); if (ui.mode === 'live') live(); }; });
  $('#equip').onchange = e => { ui.equipment = e.target.checked ? 'gsuit' : 'none'; recompute(); };
  $('#calm').checked = ui.calm; $('#calm').onchange = e => { ui.calm = e.target.checked; draw(); };
  $('#stack-all').onclick = () => { D.mod_order.forEach(m => ui.mods.add(m)); setMod(D.mod_order[0], true); };
  $('#stack-none').onclick = () => { ui.mods.clear(); setMod(D.mod_order[0], false); };
  $('#stack-next').onclick = () => { const m = D.mod_order.find(x => !ui.mods.has(x)); if (m) setMod(m, true); };
  $('#r-g').oninput = e => { $('#r-g-o').textContent = (+e.target.value).toFixed(1) + ' G'; };
  $('#r-go').onclick = startRide;
  $('#l-g').oninput = live; $('#l-up').oninput = live;
  addEventListener('resize', draw);
  $('#r-g-o').textContent = (+$('#r-g').value).toFixed(1) + ' G';
  recompute();
  window.__humang = { ready: true, data: D, params, hold, step, newState, duty, envelope, longestG, ui, setMod, setMode, startRide };
  if (location.hash === '#stack') $('#stack-all').click();
}
boot();
