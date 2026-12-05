// The working week under thrust in the browser: a mirror of lab/studies/sustained-burn/model.py run() and verdicts(), on the body of
// human-model.js. The schedule, rules and bodies come from human_g.json ("week"); tools/web_check.py compares the verdicts with the study.
import { params, newState, step } from './human-model.js';

let W;
export function initWeek(week) { W = week; return week; }

// a week as a resumable walk through the schedule, so a page can play it and a check can run it to the end
export function newWeek(body, g, days = W.days, dt = W.dt_s, schedule = null) {
  const b = W.bodies[body];
  return { body, g, days, dt, schedule: schedule || W.schedule, p: params(b.mods, b.health), s: newState(), d: 0, bi: 0, i: 0,
    alive: true, conscious: true, loc: null, rows: [], day: null, blk: null, last: null, done: false };
}

function openBlock(Wk) {
  const blk = Wk.schedule[Wk.bi];
  Wk.blk = { blk, n: Math.round(blk.h * 3600 / Wk.dt), okCap: 0, okArms: 0, cap: 0, satMin: 100, hrMax: 0, start: sum(Wk.s.F), rising: 0, harm: 0 };
}
const sum = F => Object.values(F).reduce((a, v) => a + v, 0);
const maxv = F => Math.max(...Object.values(F));
const argmax = F => Object.keys(F).reduce((a, k) => (F[k] > F[a] ? k : a), Object.keys(F)[0]);

// one time step; returns the body read-out
export function advance(Wk) {
  if (Wk.done) return Wk.last;
  if (!Wk.day) { Wk.day = { day: Wk.d + 1, blocks: {}, morning: { ...Wk.s.F } }; }
  if (!Wk.blk) openBlock(Wk);
  const B = Wk.blk, s = Wk.s, before = { ...s.F };
  const r = step(Wk.p, s, Wk.g, Wk.conscious ? B.blk.theta : 90, Wk.dt);
  B.cap += r.capability; B.satMin = Math.min(B.satMin, r.sat); B.hrMax = Math.max(B.hrMax, r.hr);
  if (r.capability >= W.operate_cap && s.conscious) B.okCap++;
  if (r.motor >= W.rules.arms && s.conscious) B.okArms++;
  if (Object.keys(before).some(k => s.F[k] > before[k] + 1e-12)) B.rising++;
  if (r.worst > W.rules.harm_strain) B.harm += Wk.dt;
  if (Wk.conscious && !s.conscious) Wk.loc = { day: Wk.d + 1, block: B.blk.block, cause: r.cause, hour: Math.round(s.t / 360) / 10 };
  Wk.conscious = Wk.conscious && s.conscious; Wk.alive = Wk.alive && s.alive;
  Wk.last = { ...r, block: B.blk.block, day: Wk.d + 1, hour: (s.t / 3600) % 24 };
  if (++Wk.i >= B.n) closeBlock(Wk);
  return Wk.last;
}

function closeBlock(Wk) {
  const B = Wk.blk, blk = B.blk, n = B.n, R = W.rules;
  const done = (!blk.needs_cap || B.okCap >= R.done_share * n) && (!blk.needs_arms || B.okArms >= R.done_share * n);
  Wk.day.blocks[blk.block] = { done: done && Wk.conscious, capability: B.cap / n, sat_min: B.satMin, hr_max: B.hrMax,
    strain_change: sum(Wk.s.F) - B.start, rising_share: B.rising / n, harm_h: Math.round(B.harm / 36) / 100 };
  Wk.blk = null; Wk.i = 0; Wk.bi++;
  if (Wk.bi >= Wk.schedule.length) {
    const D = Wk.day, F = Wk.s.F;
    Wk.rows.push({ day: D.day, blocks: D.blocks, sleep_restorative: D.blocks.sleep.rising_share <= R.sleep_rising,
      operational: Object.values(D.blocks).every(v => v.done), harm_h: Object.values(D.blocks).reduce((a, v) => a + v.harm_h, 0),
      morning_strain: maxv(D.morning), evening_strain: maxv(F), channel: maxv(F) > 0 ? argmax(F) : null });
    Wk.day = null; Wk.bi = 0; Wk.d++;
    if (Wk.d >= Wk.days) { Wk.done = true; Object.assign(Wk, verdicts(Wk)); }
  }
}

export function verdicts(Wk) {
  const rows = Wk.rows, R = W.rules, lived = Wk.conscious;
  const operational = lived && rows.every(r => r.operational);
  const m = rows.map(r => r.morning_strain).concat([rows[rows.length - 1].evening_strain]);
  const growth = m.length > 2 ? (m[m.length - 1] - m[1]) / Math.max(1, m.length - 2) : 0;
  const steady = growth <= R.growth_tol, restful = rows.every(r => r.sleep_restorative), harmless = rows.every(r => r.harm_h === 0);
  const sustainable = operational && steady && restful && harmless;
  const verdict = sustainable ? 'SUSTAINABLE' : operational ? 'OPERATIONAL' : lived ? 'CONSCIOUS' : Wk.alive ? 'SURVIVES' : 'DOES NOT SURVIVE';
  const why = sustainable ? [] : [['loses consciousness', !lived], ['cannot do the work', lived && !operational], ['sleep does not restore', !restful],
    ['strain grows day by day', !steady], ['hours in the harm range', !harmless]].filter(x => x[1]).map(x => x[0]);
  return { verdict, survives: Wk.alive, conscious: lived, operational, sleep_restorative: restful, strain_growth_per_day: growth,
    harm_h: rows.reduce((a, r) => a + r.harm_h, 0), why };
}

export function runWeek(body, g, days, dt) { const Wk = newWeek(body, g, days, dt); while (!Wk.done) advance(Wk); return Wk; }
