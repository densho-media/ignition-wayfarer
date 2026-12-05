// The coupled flight in the browser: a mirror of lab/studies/fortress-flight/model.py (configs read from flight.json, the body
// from human-model.js). One continuous loop: ship -> acceleration -> body -> pilot capability -> pilot action -> ship.
// tools/web_check.py runs the scripted cases with node and compares them with the study's results.
import { params, newState, step as bodyStep } from './human-model.js';

const G0 = 9.80665;
let F;                                   // flight.json: configs, assume, scenario, operate_cap, postures
export function initFlight(data) { F = data; return data; }

export function gLimit(c, m) { return c.thrust_allow_N ? c.thrust_allow_N / (m * G0) : c.g_limit; }

export function drive(c, sh, g) {
  let Fn = g * G0 * sh.m; const P = c.jet_W * c.power_factor, Fcap = 2 * P / c.ve;
  let ve, regime, extra = 0, Pj;
  if (Fn <= Fcap) { ve = c.ve; regime = c.power_factor === 1 ? 'cruise' : 'sprint'; Pj = 0.5 * Fn * ve; }
  else if (c.surge && sh.reserve > 0) { ve = 2 * P / Fn; regime = g <= 3.05 ? 'surge' : 'emergency'; Pj = P; extra = Fn / ve - Fcap / c.ve; }
  else { Fn = Fcap; ve = c.ve; regime = c.power_factor === 1 ? 'cruise' : 'sprint'; Pj = P; }
  const fAbs = c.power_factor > 1 ? (c.f_abs_sprint ?? c.f_abs) : c.f_abs;
  return { F: Fn, ve, regime, flow: Fn / ve, flow_extra: extra, jet_W: Pj, q_in: fAbs * Pj / c.eta, q_out: c.reject_W * (c.reject_factor ?? 1),
    q_cool: extra * F.assume.coolant_MJ_kg * 1e6 * F.assume.coolant_routed };
}

export function newShip(c) {
  return { t: 0, m: (c.arrival_t + c.reserve_t) * 1e3, reserve: c.reserve_t * 1e3, x: 0, y: 0, vx: 0, vy: 0, th: 0, w: 0,
    g: 0, g_cmd: 0, heat: 0, ramp_target: 0, overshoot: 0, used: 0 };
}

export function shipStep(c, sh, dt, thCmd) {
  const L = c.length_m, aMax = F.assume.lateral_end_g * G0 / (L / 2), err = thCmd - sh.th, stop = sh.w ** 2 / (2 * aMax);
  let acc = Math.abs(err) > stop + 1e-9 ? aMax * (err > 0 ? 1 : -1) : Math.abs(sh.w) > 1e-9 ? -aMax * (sh.w > 0 ? 1 : -1) : 0;
  if (Math.abs(err) < 1e-4 && Math.abs(sh.w) < aMax * dt) { sh.th = thCmd; sh.w = 0; acc = 0; }
  sh.w += acc * dt; sh.th += sh.w * dt;
  const lim = gLimit(c, sh.m), gc = Math.min(sh.g_cmd, lim);
  if (Math.abs(gc - sh.ramp_target) > 1e-6) {
    const dg = gc - sh.g, T = Math.max(Math.abs(dg) / c.onset_g_s, 1e-3);
    sh.overshoot = Math.abs(dg) > 1e-6 ? dg / (Math.PI * c.f1_Hz * T) : 0; sh.ramp_target = gc;
  }
  const sg = c.onset_g_s * dt;
  sh.g = Math.abs(gc - sh.g) <= sg ? gc : sh.g + sg * (gc > sh.g ? 1 : -1);
  const d = sh.g > 0 ? drive(c, sh, sh.g) : { F: 0, ve: c.ve, regime: 'coast', flow: 0, flow_extra: 0, jet_W: 0, q_in: 0, q_out: c.reject_W, q_cool: 0 };
  if (d.F < sh.g * G0 * sh.m - 1) sh.g = d.F / (sh.m * G0);
  const a = d.F / sh.m;
  sh.vx += a * Math.cos(sh.th) * dt; sh.vy += a * Math.sin(sh.th) * dt; sh.x += sh.vx * dt; sh.y += sh.vy * dt;
  const dm = d.flow * dt; sh.m -= dm; sh.used += dm; sh.reserve = Math.max(0, sh.reserve - d.flow_extra * dt);
  sh.heat = Math.max(0, sh.heat + (d.q_in - d.q_out - d.q_cool) * dt);
  const gDyn = sh.g + Math.max(0, sh.overshoot), lat = Math.abs(acc) * (L / 2) / G0;
  sh.t += dt;
  return { regime: d.regime, thrust_N: d.F, ve: d.ve, g: sh.g, g_limit: lim, dlf: sh.g > 0.05 ? gDyn / sh.g : 1,
    structure_use: lim ? gDyn / (lim * c.dlf_design) : 0, lateral_end_g: lat, lateral_use: lat / F.assume.lateral_end_g, spin_end_g: sh.w ** 2 * (L / 2) / G0,
    heat_debt: sh.heat / F.assume.buffer_J, q_net_W: d.q_in - d.q_out - d.q_cool, flow: d.flow, rot_acc: acc };
}

// ---- one flight: the same phases as model.py fly(); the pilot is a function (scripted, or the visitor's queued commands) ----
export function newFlight(cfgId, mods = [], posture = 'couch', plan = 'emergency', health = {}, scen = null) {
  const S = scen || F.scenario, c = F.configs[cfgId];
  return { S, c, cfgId, plan, posture, sh: newShip(c), p: params(mods, health), body: newState(), thB: F.postures[posture].theta_deg, mods,
    gPlan: S.plans[plan], phase: 'detect', thCmd: 0, extended: false, incap: 0, guardian: false, half: S.cloud_half_width_m,
    burnEnd: null, fullAt: null, yCross: null, last: null, log: [], decidedAt: null, prepAt: null, capable: true };
}
// the scripted pilot of model.py: decides at decision_s, extends at the track update if able
export const scripted = (Fl, t) => { const at = Fl.S.detect_s + F.assume.decision_s; return { decide: t >= at ? Fl.plan : null, at, extend: true }; };

export function tick(Fl, dt, pilot = scripted) {
  const { S, c, sh } = Fl, t = sh.t;
  if (t >= S.update_s && Fl.half !== S.cloud_half_width_update_m) { Fl.half = S.cloud_half_width_update_m; Fl.log.push([+t.toFixed(1), 'update']); }
  const capable = Fl.body.conscious && (Fl.last ? Fl.last.capability : 1) >= F.operate_cap;
  Fl.capable = capable; Fl.incap = capable ? 0 : Fl.incap + dt;
  if (!Fl.guardian && Fl.incap >= F.assume.guardian_s) { Fl.guardian = true; Fl.log.push([+t.toFixed(1), 'guardian']); }
  const cmd = pilot(Fl, t);
  if (Fl.decidedAt == null && cmd.decide && capable && t >= (cmd.at ?? t) - 1e-9) {
    Fl.decidedAt = t; Fl.plan = cmd.decide; Fl.gPlan = S.plans[cmd.decide]; Fl.prepAt = (cmd.at ?? t) + S.prep_s[Fl.posture]; Fl.log.push([+t.toFixed(1), 'decide']);
  }
  if (Fl.phase === 'detect' && Fl.prepAt != null && t >= Fl.prepAt) { Fl.phase = 'turn'; Fl.thCmd = Math.PI / 2; Fl.log.push([+t.toFixed(1), 'turn']); }
  if (Fl.phase === 'turn' && Math.abs(sh.th - Fl.thCmd) < 1e-3 && Math.abs(sh.w) < 1e-4) { Fl.phase = 'burn'; sh.g_cmd = Fl.gPlan; Fl.log.push([+t.toFixed(1), 'burn']); }
  if (Fl.phase === 'burn') {
    if (Fl.fullAt == null && sh.g >= Math.min(Fl.gPlan, gLimit(c, sh.m)) - 1e-6) Fl.fullAt = t;
    if (t >= S.update_s && !Fl.extended && capable && cmd.extend) { Fl.extended = true; Fl.log.push([+t.toFixed(1), 'extend']); }
    const hold = Fl.extended ? S.max_full_s[Fl.plan] : S.committed_s[Fl.plan];
    const outOfMass = c.surge && Fl.gPlan > 1 && sh.reserve <= 0;
    if ((Fl.fullAt != null && t >= Fl.fullAt + hold) || t >= S.cross_s || outOfMass || (cmd.cut && capable)) {
      Fl.phase = 'recover'; sh.g_cmd = 0; Fl.burnEnd = t; Fl.log.push([+t.toFixed(1), 'end']);
    }
  }
  const r = shipStep(c, sh, dt, Fl.thCmd);
  if (Fl.yCross == null && sh.t >= S.cross_s - 1e-9) Fl.yCross = sh.y;
  const load = r.g > 0 ? r.g : 0;
  const b = bodyStep(Fl.p, Fl.body, load >= 1 ? Math.max(1, load) : Math.max(load, 0) + 1e-9, Fl.thB, dt);
  Fl.last = { ...r, capability: b.capability, body: b };
  return Fl.last;
}

export function outcome(Fl) {
  const y = Fl.yCross != null ? Fl.yCross : Fl.sh.y;
  return { y_cross_km: Math.abs(y) / 1e3, clear_km: (Math.abs(y) - Fl.S.cloud_half_width_update_m) / 1e3, clears: Math.abs(y) > Fl.S.cloud_half_width_update_m,
    extended: Fl.extended, guardian: Fl.guardian, propellant_t: Fl.sh.used / 1e3, reserve_t: Fl.sh.reserve / 1e3 };
}

// the whole scripted case without a display (the audit and the comparison table)
export function runCase(cfgId, mods, posture, plan, dt = 0.1, until = 200) {
  const Fl = newFlight(cfgId, mods, posture, plan); let lowCap = 1, peakS = 0, peakL = 0, loc = false;
  while (Fl.sh.t < until - 1e-9) {
    const r = tick(Fl, dt); lowCap = Math.min(lowCap, r.capability); peakS = Math.max(peakS, r.structure_use); peakL = Math.max(peakL, r.lateral_use);
    if (!Fl.body.conscious) loc = true;
  }
  return { ...outcome(Fl), lowest_capability: lowCap, peak_structure_use: peakS, peak_lateral_use: peakL, lost_consciousness: loc };
}
