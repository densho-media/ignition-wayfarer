// The human acceleration model in the browser: a mirror of lab/studies/human-acceleration/model.py (params, step, hold, duty).
// Every parameter comes from human_g.json (init(data)); tools/web_check.py compares this mirror with the study's check points.
// Shared by the engineering page (human-g.js) and the experience (burn.js): one model, two presentations.
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const KEEP_MAX = ['motor_g0', 'motor_g1', 'acute_g'];
let D, K;
export function init(data) { D = data; K = data.const; return data; }

// ---- the model (mirror of model.py) ----
export function params(mods = [], health = {}) {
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
  // couplings and the metabolic load follow how well each fitted mod works: a failed mod (health 0) is the body without it
  const hs = m => (mods.includes(m) ? clamp(health[m] ?? 1) : 0);
  for (const cp of D.couplings) { const w = hs(cp.has) * (1 - hs(cp.lacks)); if (w > 0) gain[cp.channel] *= w === 1 ? cp.gain : 1 + (cp.gain - 1) * w; }
  const extra = D.metabolic_load * mods.filter(m => m !== 'metabolic').reduce((a, m) => a + hs(m), 0) * (1 - 0.75 * hs('metabolic'));
  return { body, ch, gain, meta_extra: extra, mods };
}
export function newState() {
  const F = {};
  for (const k of D.order) F[k] = 0;
  return { t: 0, baro: 0, pool: 0, reserve: 1, sat: D.body.sat_rest, effort: 0, conscious: true, alive: true, F };
}
export function column(body, g, thetaDeg) {
  const th = thetaDeg * Math.PI / 180;
  return K.RHO_BLOOD * K.G0 * g * (body.h_heart_eye_m * Math.cos(th) + body.h_heart_eye_ap_m * Math.sin(th)) / K.MMHG;
}
export function step(p, s, g, thetaDeg, dt, equipment = 'none') {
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
export function hold(p, g, thetaDeg, equipment = 'none', onset = 1) {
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
export const envelope = (mods, posture, equipment = 'none', health = {}) => { const p = params(mods, health); return D.g_grid.map(g => hold(p, g, D.postures[posture].theta_deg, equipment)); };
export function longestG(env, key, seconds) {
  let best = null;
  for (let i = 0; i + 1 < env.length; i++) {
    const a = env[i], b = env[i + 1], ta = a[key] ?? 1e12, tb = b[key] ?? 1e12;
    if (ta >= seconds) {
      best = a.g;
      if (tb < seconds && tb > 0) best = a.g * Math.pow(b.g / a.g, (Math.log(ta) - Math.log(seconds)) / (Math.log(ta) - Math.log(tb)));
      else if (tb >= seconds) best = b.g;      // the top of the grid holds too: the grid's edge (40 G or more)
    }
  }
  return best;
}
export function duty(mods, g, uprightH, days, dt = 60) {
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


// a flown profile [[t_s, g], ...], linear between points
export function profG(prof, t) { let i = 0; while (i + 1 < prof.length - 1 && prof[i + 1][0] <= t) i++; const [t0, g0] = prof[i], [t1, g1] = prof[i + 1]; return g0 + (g1 - g0) * clamp((t - t0) / (t1 - t0)); }
export function runProfile(mods, posture, prof, dt = 0.1) {       // the same run without a display (lab/studies/fortress-manoeuvre crew_emergency)
  const p = params(mods), s = newState(), th = D.postures[posture].theta_deg; let minCap = 1, lost = null;
  while (s.t < prof[prof.length - 1][0] - 1e-9) { const r = step(p, s, profG(prof, s.t), th, dt); minCap = Math.min(minCap, r.capability); if (!s.conscious && lost === null) lost = s.t; }
  return { min_capability: minCap, stays_conscious: lost === null, lost_at_s: lost };
}
