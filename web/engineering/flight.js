// Experience · High-g flight (engineering/flight/, tools/story_flight.py). The coupled loop of flight-model.js, a mirror of
// lab/studies/fortress-flight/model.py: the ship sets the acceleration, the body (human-model.js) sets the pilot's capability, the
// pilot's commands (or the flight computer, when the pilot cannot) set the ship. The visitor is the pilot: decide the plan, then
// extend or cut the burn when the track changes, if the body still allows it. Senses (senses.js) show the body state; nothing feeds back.
import { init, params } from './human-model.js';
import { initFlight, newFlight, tick, outcome, gLimit, runCase } from './flight-model.js';
import { couchParts, couchEye, crewFigure, drawWeightScreen } from './couch-scene.js';
import { perceive, applyVision, Sound, Voice } from './senses.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const mmss = t => `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
const STACK_KEY = 'wf-burnstack';            // written by The Burn (burn.js) when a Burnmod is fitted: the journey's body
const DT = 0.1, END_AFTER = 20, PAST_LIMIT = 1.02;
const HUMAN = '../human-g/human_g.json', FLIGHT = 'flight.json', SHIP_SHAPE = '../fortress/fortress.json', NEXT = '../ignition/';   // relative to the page (engineering/flight/), not to this script              // model step; the run ends this long after the cloud has crossed

let H, FD, THREE, renderer, station, outside;
const ui = { stage: 'setup', sound: false, voice: false, vision: true, motion: !matchMedia('(prefers-reduced-motion: reduce)').matches,
  speed: 1, view: 'follow', run: null, acc: 0, last: 0, said: new Set(), cmd: { decide: null, extend: false, cut: false }, hist: [] };
const sound = new Sound(), voice = new Voice();

function journeyStack() { try { const v = JSON.parse(localStorage.getItem(STACK_KEY)); return Array.isArray(v) ? H.mod_order.filter(m => v.includes(m)) : []; } catch { return []; } }
function bodyMods(v) { return v === 'stack' ? [...H.mod_order] : v === 'journey' ? journeyStack() : []; }
function say(html, actions = [], who = 'Wayfarer flight computer') {
  $('#b-line').innerHTML = html; $('#f-who').textContent = who; $('.b-who').textContent = who.startsWith('Dr.') ? 'LT' : 'FC';
  const box = $('#b-actions'); box.innerHTML = '';
  for (const [label, fn, kind, id] of actions) { const b = document.createElement('button'); b.textContent = label; if (kind) b.className = kind; if (id) b.id = id; b.onclick = fn; box.append(b); }
  voice.say(html);
}
const once = (k, html, who) => { if (ui.said.has(k)) return; ui.said.add(k); say(html, ui.actions || [], who); };

// ---- the pilot: the visitor's commands, gated by the body in the model (flight-model.js tick() ignores them when incapable) ----
const visitor = () => ({ ...ui.cmd });
const autopilot = (Fl, t) => ({ decide: t >= Fl.S.detect_s + FD.assume.decision_s ? Fl.plan : null, at: Fl.S.detect_s + FD.assume.decision_s, extend: true });

function start(skip = false) {
  const cfg = $('#f-ship').value, mods = bodyMods($('#f-body').value), posture = $('#f-posture').value;
  const Fl = newFlight(cfg, mods, posture, 'emergency');
  ui.run = Fl; ui.acc = 0; ui.hist = []; ui.said.clear(); ui.cmd = { decide: null, extend: false, cut: false }; ui.peak = { s: 0, l: 0, h: 0, capLow: 1 }; ui.skip = skip;
  $('#flight').dataset.stage = ui.stage = 'run'; $('#f-out').innerHTML = '';
  if (!skip) $('#b-stage').scrollIntoView({ block: 'start', behavior: ui.motion ? 'smooth' : 'auto' });
  const S = Fl.S, c = Fl.c, lim = gLimit(c, Fl.sh.m);
  const can = c.surge ? `Surge ${S.plans.surge} g holds up to an hour; emergency ${S.plans.emergency} g at most a minute.` : `This ship's structure allows ${lim.toFixed(2)} g. It has no surge.`;
  ui.actions = [[`Surge ${S.plans.surge} g`, () => decide('surge'), 'secondary', 'f-surge'], [`Emergency ${S.plans.emergency} g`, () => decide('emergency'), '', 'f-emerg']];
  say(`<b>Debris.</b> A fragment cloud is crossing the corridor ahead: it reaches our track in ${S.cross_s} s. Its edge is ${S.cloud_half_width_m / 1e3} km either side. ${can} Choose the avoidance plan.`, ui.actions);
  if (skip) { while (!ui.run.done) advance(DT, autopilot); finish(); }
}
function decide(plan) { const Fl = ui.run; if (!Fl || Fl.decidedAt != null) return; ui.cmd.decide = plan; ui.cmd.at = Math.max(Fl.sh.t, Fl.S.detect_s + FD.assume.decision_s); }   // reading the alarm and choosing takes decision_s at best
function extend() { ui.cmd.extend = true; }
function cut() { ui.cmd.cut = true; }

function advance(dt, pilot = visitor) {
  const Fl = ui.run; if (!Fl || Fl.done) return;
  ui.acc += dt;
  while (ui.acc >= DT - 1e-9 && !Fl.done) {
    ui.acc -= DT;
    // no decision after 15 s: the flight computer flies the station's standing avoidance plan (the emergency)
    if (pilot === visitor && Fl.decidedAt == null && !ui.cmd.decide && Fl.sh.t >= 15 && Fl.capable) { ui.cmd.decide = 'emergency'; ui.cmd.at = Fl.sh.t; ui.cmd.auto = true; }
    if (pilot === visitor && ui.cmd.decide && Fl.decidedAt == null) Fl.plan = ui.cmd.decide;
    const r = tick(Fl, DT, pilot);
    const P = ui.peak; P.s = Math.max(P.s, r.structure_use); P.l = Math.max(P.l, r.lateral_use); P.h = Math.max(P.h, r.heat_debt); P.capLow = Math.min(P.capLow, r.capability);
    if (Math.round(Fl.sh.t * 10) % 10 === 0) ui.hist.push({ t: Fl.sh.t, x: Fl.sh.x, y: Fl.sh.y });
    if (!ui.skip) narrate(Fl, r);
    if (Fl.sh.t >= Fl.S.cross_s + END_AFTER) Fl.done = true;
  }
  if (Fl.done && !ui.skip) finish();
}

// ---- the steps of the page: one approach played from one moment to another, seen from the couch or from outside ----
let told = null;
const CLOSE_LOOK = 0.6, SCREENS_LOOK = 0.55, SCREENS_LOOK_TALL = 0.7;
function tell({ ship = 'fortress_f', rebuilt = false, posture = 'couch', from = 0, to = 0, seconds = 5, outside: watch = false }) {
  const Fl = ui.run = newFlight(ship, rebuilt ? [...H.mod_order] : [], posture, 'emergency');
  ui.skip = true; ui.hist = []; ui.acc = 0; ui.peak = { s: 0, l: 0, h: 0, capLow: 1 };
  ui.stage = 'run'; ui.view = watch ? 'outside' : 'couch';
  told = { at: from, to, rate: (to - from) / seconds };
  resize();
  while (Fl.sh.t < (ui.motion ? from : (told.at = to)) - DT / 2) advance(DT, autopilot);
}
function drawPlainMap(cv, Fl) {
  const c = cv.getContext('2d'), w = cv.width, h = cv.height, S = Fl.S, sh = Fl.sh, ahead = S.v_approach_m_s * S.cross_s;
  const place = (aside, far) => [w * (0.24 + 0.62 * aside / S.cloud_half_width_update_m), h * (0.88 - 0.62 * far / ahead)];
  c.fillStyle = '#05080D'; c.fillRect(0, 0, w, h); c.textBaseline = 'alphabetic'; c.font = `600 ${0.075 * h}px system-ui, sans-serif`;
  const [edge, cy] = place(Fl.half, ahead);
  c.fillStyle = 'rgba(255,107,91,0.35)'; c.fillRect(0, cy - 0.04 * h, edge, 0.08 * h);
  c.fillStyle = '#FF8F84'; c.fillText('Broken metal', 0.04 * w, cy - 0.08 * h);
  c.strokeStyle = '#6FB6E8'; c.lineWidth = 0.012 * h; c.beginPath();
  for (const p of ui.hist) c.lineTo(...place(p.y, S.v_approach_m_s * p.t + p.x));
  c.stroke();
  const left = Math.max(0, S.cross_s - sh.t), far = S.v_approach_m_s * sh.t + sh.x, [x, y] = place(sh.y, far);
  c.setLineDash([14, 12]); c.strokeStyle = '#DCE8F5'; c.beginPath(); c.moveTo(x, y); c.lineTo(...place(sh.y + sh.vy * left, far + (S.v_approach_m_s + sh.vx) * left)); c.stroke(); c.setLineDash([]);
  c.save(); c.translate(x, y); c.rotate(sh.th); c.fillStyle = '#DCE8F5'; c.beginPath(); c.moveTo(0, -0.05 * h); c.lineTo(0.025 * h, 0.04 * h); c.lineTo(-0.025 * h, 0.04 * h); c.fill(); c.restore();
  c.fillStyle = '#DCE8F5'; c.textAlign = x > 0.6 * w ? 'right' : 'left'; c.fillText('Your ship', x + (x > 0.6 * w ? -0.06 : 0.06) * h, y + 0.03 * h); c.textAlign = 'left';
}
function drawPlainScreens(S, Fl, r) {
  const awake = Fl.body.conscious, able = awake && Fl.capable, sh = Fl.sh;
  const past = sh.y + sh.vy * Math.max(0, Fl.S.cross_s - sh.t) > Fl.half;
  drawPlainMap(S.tac, Fl);
  drawWeightScreen(S.pan, Fl.burnEnd != null && awake ? { g: sh.g, good: past, status: past ? 'You get past it' : 'You will hit it' }
    : { g: sh.g, good: able, status: able ? 'Your hands work' : awake ? 'Hands too heavy' : 'You have fainted' });
}
function look(close) { ui.close = close; resize(); }

// ---- the guide follows the phases of the run ----
function narrate(Fl, r) {
  const S = Fl.S, t = Fl.sh.t, lg = Fl.log[Fl.log.length - 1];
  if (lg && lg !== ui.lastLog) {
    ui.lastLog = lg; const [, ev] = lg;
    if (ev === 'decide') { ui.actions = []; say(`${ui.cmd.auto ? 'No crew decision in 15 s. Flying the standing avoidance plan: ' : 'Plan committed: '}<b>${S.plans[Fl.plan]} g ${Fl.plan}</b>, held ${S.committed_s[Fl.plan] >= 3600 ? 'until the cloud passes' : S.committed_s[Fl.plan] + ' s at full load'}. ${Fl.posture === 'couch' ? 'Couch lock in ' + S.prep_s.couch + ' s.' : 'You are not on a couch: strap into the console seat, ' + S.prep_s.upright + ' s.'}`); }
    if (ev === 'turn') say(`Crew secured. <b>Turning a quarter turn.</b> The nose swings across the corridor, but look at the velocity on the display: turning does not change where we are going. A ${Math.round(Fl.c.length_m)} m ship turns slowly; its ends may feel only ${FD.assume.lateral_end_g} g sideways.`);
    if (ev === 'burn') say(`Nose across the corridor. <b>Drive to ${Math.min(Fl.gPlan, gLimit(Fl.c, Fl.sh.m)).toFixed(Fl.gPlan > 1 ? 0 : 2)} g</b> at ${Fl.c.onset_g_s} g per second. Now the velocity turns, and the path bends away from the cloud.`);
    if (ev === 'update') {
      ui.actions = [['Extend the burn', extend, '', 'f-extend'], ['Cut thrust', cut, 'secondary', 'f-cut']];
      say(`<b>Track update:</b> the cloud is wider. Its edge is now ${S.cloud_half_width_update_m / 1e3} km out. The committed burn will not clear it. ${Fl.c.surge ? `Doctrine allows ${S.max_full_s[Fl.plan] >= 3600 ? 'the surge for an hour' : S.max_full_s[Fl.plan] + ' s at ' + S.plans[Fl.plan] + ' g'}: extending is a crew decision.` : 'There is nothing more this drive can give.'}`, ui.actions);
    }
    if (ev === 'extend') { ui.actions = []; say('Burn extended on the pilot\'s command.'); }
    if (ev === 'guardian') say(`<b>Pilot incapable.</b> No input for ${FD.assume.guardian_s} s. The flight computer holds the committed plan: it keeps the ship flying, but it does not change a crew decision on its own.`);
    if (ev === 'end') say(`Drive off. ${Math.abs(Fl.sh.vy / 1e3).toFixed(1)} km/s across the corridor; now we coast. The cloud crosses at ${S.cross_s} s.`);
  }
  if (Fl.phase === 'burn' && t >= S.update_s && !Fl.extended && !Fl.capable) {
    const b = $('#f-extend'); if (b && !b.disabled) { b.disabled = true; b.textContent = 'Your hands do not answer'; }
    once('incap', `<b>You cannot.</b> At ${r.g.toFixed(1)} g your arms weigh more than you can lift, and thinking is slow: capability ${r.capability.toFixed(2)}, below the ${FD.operate_cap} a new decision needs.`, 'Ship\'s physician');
  }
}

const SURGE_SHIPS = ['fortress_f', 'fortress_s'];
function besideTheOtherShip(Fl, o) {
  const otherId = SURGE_SHIPS.find(id => id !== Fl.cfgId), other = FD.configs[otherId];
  if (!Fl.c.surge || !other) return '';
  const theirs = runCase(otherId, Fl.mods, Fl.posture, Fl.plan), tonnes = v => `${v.toFixed(v < 10 ? 1 : 0)} t`;
  const same = Math.abs(theirs.y_cross_km - o.y_cross_km) < 1;
  return `<p><b>What the ship changes:</b> ${other.name} ${same ? 'would have flown the same path, because both ships push as hard as the pilot asks' : `with an attentive pilot gets ${theirs.y_cross_km.toFixed(0)} km off the track`}.
It pays differently: ${tonnes(theirs.propellant_t)} of reaction mass where this ship used ${tonnes(o.propellant_t)}.</p>`;
}

function finish() {
  const Fl = ui.run, o = outcome(Fl), P = ui.peak, c = Fl.c;
  $('#flight').dataset.stage = ui.stage = 'done';
  const S = Fl.S, mods = Fl.mods.length;
  const body = mods === 7 ? 'with the full Burn Stack' : mods ? `with ${mods} of the 7 Burnmods` : 'as a natural human';
  $('#f-out').innerHTML = `<h3>${o.clears ? 'Clear' : 'Hit'}: ${o.y_cross_km.toFixed(0)} km off the track, the cloud edge at ${S.cloud_half_width_update_m / 1e3} km</h3>
<p>${c.name}, flown ${body}${Fl.posture === 'upright' ? ', caught upright' : ''}. ${o.extended ? 'You extended the burn.' : Fl.guardian ? 'The flight computer flew the committed burn while you could not.' : 'The burn was not extended.'}</p>
<dl class="f-cost"><div><dt>Reaction mass</dt><dd>${o.propellant_t.toFixed(0)} t</dd></div><div><dt>Surge reserve left</dt><dd>${c.surge ? o.reserve_t.toFixed(0) + ' t' : 'none fitted'}</dd></div>
<div><dt>Core load, peak</dt><dd>${Math.round(100 * P.s)} %</dd></div><div><dt>Sideways at the ends</dt><dd>${Math.round(100 * P.l)} %</dd></div>
<div><dt>Heat Debt, peak</dt><dd>${(100 * P.h).toFixed(1)} %</dd></div><div><dt>Your lowest capability</dt><dd>${P.capLow.toFixed(2)}</dd></div></dl>
<p class="meta">Loads are shares of the limit the structure is designed for (dynamic ramp load included). Heat Debt is the share of the hot loop's buffer used. TRAINING SIMULATION, research scenario.</p>
<p><button id="f-again">Fly it again</button> <button class="secondary" id="f-other">${mods === 7 ? 'Fly it as a natural human' : 'Fly it with the full Burn Stack'}</button> <a class="button secondary" href="${NEXT}">Next: First Ignition</a></p>`;
  $('#f-out').insertAdjacentHTML('beforeend', besideTheOtherShip(Fl, o));
  $('#f-again').onclick = () => start(); $('#f-other').onclick = () => { $('#f-body').value = mods === 7 ? 'natural' : 'stack'; start(); };
  say(o.clears ? `Clear by ${o.clear_km.toFixed(0)} km. The ship made the thrust; the pilot made the decision.` : `Short by ${Math.abs(o.clear_km).toFixed(0)} km. ${!c.surge ? 'This ship cannot push harder than its own drive.' : Fl.guardian && !o.extended ? 'The ship had the thrust. The pilot could not ask for it.' : 'Too little, too late.'}`, [], o.clears ? 'Wayfarer flight computer' : 'Ship\'s physician');
}

// ---- the tactical display: the corridor seen from above. Rotation, thrust, velocity and path drawn apart ----
function drawTac(cv, Fl, big = false) {
  const c = cv.getContext('2d'), w = cv.width, h = cv.height; c.fillStyle = '#081019'; c.fillRect(0, 0, w, h);
  const f = big ? 1 : w / 600, S = Fl ? Fl.S : FD.scenario, half = Fl ? Fl.half : S.cloud_half_width_m, upd = S.cloud_half_width_update_m;
  const span = 520e3, sx = w / (2 * span), ahead = S.v_approach_m_s * S.cross_s, sy = (h * 0.72) / ahead, ox = w / 2, oy = h * 0.86;
  const P = (y, d) => [ox + y * sx, oy - d * sy];                      // y across the corridor, d ahead of the ship's start
  c.strokeStyle = '#1C2C3D'; c.lineWidth = 1; for (let k = -500e3; k <= 500e3; k += 100e3) { const [x] = P(k, 0); c.beginPath(); c.moveTo(x, 0); c.lineTo(x, h); c.stroke(); }
  c.fillStyle = '#5B6E84'; c.font = `${Math.round(12 * f)}px ui-monospace, monospace`; c.textBaseline = 'top';
  for (const k of [-400e3, 0, 400e3]) { const [x] = P(k, 0); c.fillText(`${k / 1e3} km`, x + 3, h - 16 * f); }
  const t = Fl ? Fl.sh.t : 0, dCloud = S.v_approach_m_s * S.cross_s;           // the cloud crosses the corridor at the distance the ship reaches at cross_s
  const [cx0, cy] = P(-half, dCloud), [cx1] = P(half, dCloud);
  c.fillStyle = 'rgba(255,107,94,0.28)'; c.fillRect(cx0, cy - 10 * f, cx1 - cx0, 20 * f);
  for (let i = 0; i < 90; i++) { const u = ((i * 7919) % 1000) / 1000 * 2 - 1, v = ((i * 104729) % 1000) / 1000 - 0.5; const [x, y] = P(u * half, dCloud + v * 16e3); c.fillStyle = '#FF6B5E'; c.fillRect(x, y, 2 * f, 2 * f); }
  if (Fl && Fl.half !== upd) { const [ux0] = P(-upd, 0), [ux1] = P(upd, 0); c.setLineDash([4, 4]); c.strokeStyle = 'rgba(255,107,94,0.35)'; c.strokeRect(ux0, cy - 12 * f, ux1 - ux0, 24 * f); c.setLineDash([]); }
  c.fillStyle = '#FF8F84'; c.fillText(`cloud ${Math.max(0, S.cross_s - t).toFixed(0)} s`, cx1 + 6 * f, cy - 7 * f);
  // the ship: the path so far, the coast prediction, then the ship with its nose, thrust and velocity
  const d = sh => S.v_approach_m_s * sh.t + sh.x;
  if (Fl) {
    c.strokeStyle = '#6FB6E8'; c.lineWidth = 2 * f; c.beginPath(); ui.hist.forEach((p, i) => { const [x, y] = P(p.y, S.v_approach_m_s * p.t + p.x); i ? c.lineTo(x, y) : c.moveTo(x, y); }); c.stroke();
    const sh = Fl.sh, rem = Math.max(0, S.cross_s - sh.t), [px, py] = P(sh.y + sh.vy * rem, d(sh) + (S.v_approach_m_s + sh.vx) * rem);
    const [x, y] = P(sh.y, d(sh)); c.setLineDash([5, 5]); c.strokeStyle = '#DCE8F5'; c.lineWidth = 1.2 * f; c.beginPath(); c.moveTo(x, y); c.lineTo(px, py); c.stroke(); c.setLineDash([]);
    const L = 34 * f, nx = Math.sin(sh.th), ny = -Math.cos(sh.th);           // th 0: nose along the corridor (up on the display)
    c.save(); c.translate(x, y); c.rotate(sh.th); c.fillStyle = '#DCE8F5'; c.beginPath(); c.moveTo(0, -10 * f); c.lineTo(5 * f, 8 * f); c.lineTo(-5 * f, 8 * f); c.fill(); c.restore();
    const arrow = (dx, dy, len, col, lab) => { if (len < 2) return; c.strokeStyle = c.fillStyle = col; c.lineWidth = 2.4 * f; c.beginPath(); c.moveTo(x, y); c.lineTo(x + dx * len, y + dy * len); c.stroke();
      c.beginPath(); c.arc(x + dx * len, y + dy * len, 3 * f, 0, 7); c.fill(); const ex = x + dx * len, right = ex > w - 170 * f; c.textAlign = right ? 'right' : 'left'; c.fillText(lab, ex + (right ? -6 : 5) * f, y + dy * len + off * f); c.textAlign = 'left'; };
    let off = -6; if (sh.g > 0.01) { off = 6; arrow(nx, ny, L * (0.6 + clamp(sh.g / 10)) + 8 * f, '#FFB14A', `nose and thrust, ${sh.g.toFixed(1)} g`); } else arrow(nx, ny, L, '#9AA7B6', 'nose');
    off = -18;
    const vs = Math.hypot(sh.vy, S.v_approach_m_s + sh.vx), vxn = sh.vy / vs, vyn = -(S.v_approach_m_s + sh.vx) / vs;
    arrow(vxn, vyn, L * 1.6, '#7FD39B', `velocity, ${(sh.vy / 1e3).toFixed(2)} km/s across`);
  }
  c.fillStyle = '#7F93AA'; c.font = `600 ${Math.round(13 * f)}px system-ui, sans-serif`; c.fillText('TACTICAL · corridor from above', 10 * f, 8 * f);
}

// ---- the instruments: ship on the left, body on the right ----
function instruments(Fl, r) {
  const sh = Fl ? Fl.sh : null, c = Fl ? Fl.c : FD.configs[$('#f-ship').value];
  const rows = [
    ['Acceleration', sh ? `${sh.g.toFixed(2)} g` : '0.00 g', sh ? sh.g / 10 : 0, 'ship'], ['Structure', r ? `${Math.round(100 * r.structure_use)} %` : '0 %', r ? r.structure_use : 0, 'ship'],
    ['Sideways at the ends', r ? `${Math.round(100 * r.lateral_use)} %` : '0 %', r ? r.lateral_use : 0, 'ship'], ['Heat Debt', r ? `${(100 * r.heat_debt).toFixed(1)} %` : '0 %', r ? r.heat_debt : 0, 'ship'],
    ['Surge reserve', c.surge ? `${((sh ? sh.reserve : c.reserve_t * 1e3) / 1e3).toFixed(0)} t` : 'none', c.surge ? (sh ? sh.reserve / 1e3 : c.reserve_t) / c.reserve_t : 0, 'ship'],
    ['Reaction mass used', sh ? `${(sh.used / 1e3).toFixed(1)} t` : '0 t', sh ? clamp(sh.used / 1e5) : 0, 'ship'],
    ['Capability', r ? r.capability.toFixed(2) : '1.00', r ? r.capability : 1, 'body'], ['Blood oxygen', r ? `${Math.round(r.body.sat)} %` : '98 %', r ? (r.body.sat - 60) / 40 : 1, 'body'],
    ['Heart rate', r ? `${Math.round(r.body.hr)} /min` : '70 /min', r ? r.body.hr / 200 : 0.35, 'body'], ['Pressure at the eye', r ? `${Math.round(r.body.p_eye)} mmHg` : '–', r ? clamp(r.body.p_eye / 100) : 0.8, 'body']];
  $('#f-inst').innerHTML = rows.map(([k, v, f, g]) => `<div class="${g}${(g === 'ship' ? f > (k === 'Heat Debt' ? 0.95 : PAST_LIMIT) : f < 0.5) && k !== 'Acceleration' && k !== 'Reaction mass used' && k !== 'Heart rate' && k !== 'Surge reserve' ? ' warn' : ''}"><dt>${k}</dt><dd>${v}<i style="width:${(100 * clamp(f)).toFixed(0)}%"></i></dd></div>`).join('');
}

// ---- the 3D couch bay in the hub: the pilot's couch, the instrument arch carrying the tactical display, the hull ----
const mat = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.75, metalness: 0.05, ...o });
function limb(a, b, r, m) { const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), o = new THREE.Mesh(new THREE.CapsuleGeometry(r, d.length(), 6, 14), m); o.position.copy(A).addScaledVector(d, 0.5); o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); return o; }
function box(w, h, d, m, x, y, z) { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); return o; }
function ball(rx, ry, rz, m, x, y, z) { const o = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 16), m); o.scale.set(rx, ry, rz); o.position.set(x, y, z); return o; }
function buildStation() {
  const S = { scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(78, 1, 0.03, 40), t: 0 }, sc = S.scene;
  sc.background = new THREE.Color('#0A1018'); sc.fog = new THREE.Fog('#0A1018', 7, 18);
  const pad = mat('#1C2530', { roughness: 0.95 }), frame = mat('#3A4654', { roughness: 0.55, metalness: 0.5 });
  const hull = mat('#27313D', { roughness: 0.8, metalness: 0.2, side: THREE.BackSide }), strap = mat('#D8A24A'), trim = mat(css('--accent') || '#8C83C5');
  sc.add(new THREE.HemisphereLight('#B9CCE2', '#1A222C', 1.4));
  S.key = new THREE.PointLight('#E6EEF8', 20, 12, 1.4); S.key.position.set(0.4, 2.2, 0.1); sc.add(S.key);
  S.warn = new THREE.PointLight('#FF6B5E', 0, 7, 1.6); S.warn.position.set(-0.6, 1.4, 1.0); sc.add(S.warn);
  const lap = new THREE.PointLight('#FFE9CF', 2, 2.5, 1.5); lap.position.set(0, 0.75, 0.25); sc.add(lap);
  const me = S.me = new THREE.Group(); sc.add(me);
  S.crew = crewFigure(THREE); S.breathe = () => {}; S.hands = [];
  S.crew.add(me, true, figure => { S.breathe = figure.breathe; S.hands = figure.hands; });
  sc.add(couchParts(THREE, H.couch.parts.filter(p => !p.name.startsWith('Arch')), { shell: mat('#C9CED4', { roughness: 0.5 }), gel: mat('#29384A', { roughness: 0.9 }), pad, frame, accent: trim, strap,
    sensor: mat('#4FB8B2', { roughness: 0.6 }), screen: null }));
  // the arch: tactical display (left) and the ship panel (right)
  S.tac = document.createElement('canvas'); S.tac.width = 768; S.tac.height = 512; S.tacTex = new THREE.CanvasTexture(S.tac); S.tacTex.colorSpace = THREE.SRGBColorSpace;
  S.pan = document.createElement('canvas'); S.pan.width = 512; S.pan.height = 512; S.panTex = new THREE.CanvasTexture(S.pan); S.panTex.colorSpace = THREE.SRGBColorSpace;
  const arch = new THREE.Group(); arch.position.set(0, 0.84, 0.3); arch.up.set(0, 0.25, -1); const V = couchEye(THREE, H.couch); arch.lookAt(V.eye); sc.add(arch);
  const tp = new THREE.Mesh(new THREE.PlaneGeometry(0.66, 0.44), new THREE.MeshBasicMaterial({ map: S.tacTex, toneMapped: false })); tp.position.x = -0.2;
  const pp = new THREE.Mesh(new THREE.PlaneGeometry(0.4, 0.4), new THREE.MeshBasicMaterial({ map: S.panTex, toneMapped: false })); pp.position.x = 0.38;
  arch.add(tp, pp, box(1.18, 0.52, 0.05, frame, 0.0, 0, -0.04));
  for (const sx of [-1, 1]) sc.add(limb([sx * 0.52, -0.05, 0.5], [sx * 0.62, 0.84, 0.36], 0.028, frame));
  // the hub compartment, fixed to the hull: it turns with the ship (the couch turns with it; you feel it only as a slow sideways pull)
  const room = S.room = new THREE.Group(); sc.add(room);
  const wall = new THREE.Mesh(new THREE.CylinderGeometry(2.7, 2.7, 4.4, 40, 1, true), hull); wall.position.set(0, 1.5, 0.4); room.add(wall);
  for (let i = 0; i < 6; i++) { const rib = new THREE.Mesh(new THREE.TorusGeometry(2.66, 0.05, 8, 48), frame); rib.rotation.x = Math.PI / 2; rib.position.set(0, -0.5 + i * 0.75, 0.4); room.add(rib); }
  const top = new THREE.Mesh(new THREE.CircleGeometry(2.7, 40), mat('#222B36')); top.rotation.x = Math.PI / 2; top.position.set(0, 3.35, 0.4); room.add(top);
  for (let i = 0; i < 4; i++) { const a = Math.PI * (0.25 + 0.5 * i), strip = box(0.07, 2.6, 0.03, new THREE.MeshBasicMaterial({ color: '#BFD4EA' }), 2.62 * Math.cos(a), 1.6, 0.4 + 2.62 * Math.sin(a)); strip.lookAt(0, 1.6, 0.4); room.add(strip); }
  for (const a of [-1.15, -0.55, 0.55, 1.15]) { const g = new THREE.Group(), r = 1.55; g.position.set(r * Math.sin(a), 0, r * Math.cos(a)); g.rotation.y = a; g.add(box(0.6, 0.08, 1.7, pad, 0, -0.07, 0.3)); S.crew.add(g); sc.add(g); }
  S.eye = V.eye; S.look = V.look; S.camera.position.copy(S.eye); S.camera.up.copy(V.up); S.camera.lookAt(S.look);
  return S;
}
function drawPanel(cv, Fl, r) {
  const c = cv.getContext('2d'), w = cv.width; c.fillStyle = '#081019'; c.fillRect(0, 0, w, w); c.textBaseline = 'top';
  const g = Fl ? Fl.sh.g : 0, cfg = Fl ? Fl.c : FD.configs[$('#f-ship').value];
  c.fillStyle = '#7F93AA'; c.font = '600 24px system-ui, sans-serif'; c.fillText(cfg.id === 'wsi' ? "TODAY'S SHIP" : cfg.id === 'fortress_f' ? 'BRACED SHIP' : '3 g SHIP', 24, 20);
  c.fillStyle = g > 6 ? '#FFB14A' : '#DCE8F5'; c.font = '700 120px ui-monospace, monospace'; c.fillText(g.toFixed(1), 20, 60); const gw = c.measureText(g.toFixed(1)).width; c.font = '600 40px system-ui'; c.fillText('g', 32 + gw, 130);
  const bar = (y, lab, f, warn) => { c.fillStyle = '#16222F'; c.fillRect(24, y + 26, w - 48, 18); c.fillStyle = warn ? '#FF6B5E' : '#6FB6E8'; c.fillRect(24, y + 26, (w - 48) * clamp(f), 18); c.fillStyle = '#7F93AA'; c.font = '500 20px system-ui'; c.fillText(lab, 24, y); };
  bar(210, 'STRUCTURE', r ? r.structure_use : 0, r && r.structure_use > PAST_LIMIT); bar(270, 'SIDEWAYS AT THE ENDS', r ? r.lateral_use : 0, r && r.lateral_use > PAST_LIMIT); bar(330, 'PILOT CAPABILITY', r ? r.capability : 1, r && r.capability < FD.operate_cap);
  c.fillStyle = Fl && Fl.guardian ? '#FFB14A' : '#5B6E84'; c.font = '700 26px system-ui'; c.fillText(Fl && Fl.guardian ? 'FLIGHT COMPUTER HOLDS PLAN' : Fl && Fl.phase !== 'detect' ? `PHASE: ${Fl.phase.toUpperCase()}` : 'STANDBY', 24, 400);
  c.fillStyle = '#5B6E84'; c.font = '500 20px ui-monospace, monospace'; c.fillText(`T+ ${mmss(Fl ? Fl.sh.t : 0)}  TRAINING`, 24, 450);
}
function updateStation(S, Fl, r, P, dt) {
  S.t += dt; const g = Fl ? Fl.sh.g : 0, thrust = clamp(g / 10);
  const lift = Math.sin(2 * Math.PI * ui.phases.breath - 0.6), depth = P ? P.breath.depth : 1;
  S.breathe(clamp(0.5 + 0.5 * depth * lift - 0.35 * clamp((g - 1) / 9)));
  const sink = ui.motion ? 0.022 * clamp((g - 1) / 8) : 0, shake = ui.motion ? 0.0012 * thrust : 0, sway = ui.motion && r ? 0.01 * r.lateral_use * Math.sign(r.rot_acc || 0) : 0;
  S.camera.position.set(S.eye.x + shake * Math.sin(S.t * 71) + sway, S.eye.y - sink + shake * Math.sin(S.t * 93), S.eye.z); S.camera.lookAt(S.look); S.me.position.y = -sink * 0.8;
  if (P) S.hands.forEach((h, i) => { h.rotation.z = ui.motion ? 0.03 * P.heavy * Math.sin(S.t * 17 + i) : 0; });
  const alarm = Fl && (Fl.guardian || (r && r.capability < FD.operate_cap) || (Fl.phase === 'detect' && Fl.sh.t < 6)) ? 1 : 0;
  S.warn.intensity = 8 * alarm * (0.6 + 0.4 * Math.sin(S.t * 5)); S.key.intensity = 20 - 7 * alarm;
  if ((S.n = (S.n || 0) + 1) % 3 === 0) { if (told) drawPlainScreens(S, Fl, r); else { drawTac(S.tac, Fl, true); drawPanel(S.pan, Fl, r); } S.tacTex.needsUpdate = S.panTex.needsUpdate = true; }
}

const OUTSIDE_BEFORE_CROSSING_S = 14, OUTSIDE_FOV = 42, OUTSIDE_FOV_TALL = 56;
function seesOutside(Fl) {
  if (!outside || ui.view !== 'follow') return Boolean(outside) && ui.view === 'outside';
  return ui.stage !== 'run' || Fl.phase === 'turn' || Fl.sh.t > Fl.S.cross_s - OUTSIDE_BEFORE_CROSSING_S;
}

function resize() {
  const box = $('#b-stage').getBoundingClientRect(); if (renderer && box.width) {
    renderer.setPixelRatio(Math.min(box.width < 600 ? 1.5 : 1.75, devicePixelRatio || 1)); renderer.setSize(box.width, box.height, false);
    if (outside) { outside.camera.aspect = box.width / box.height; outside.camera.fov = (box.width < box.height ? OUTSIDE_FOV_TALL : OUTSIDE_FOV) * (ui.close ? CLOSE_LOOK : 1); outside.camera.updateProjectionMatrix(); }
    station.camera.aspect = box.width / box.height; station.camera.fov = (box.width < box.height ? 100 : 80) * (!told ? 1 : box.width < box.height ? SCREENS_LOOK_TALL : SCREENS_LOOK) * (ui.close ? CLOSE_LOOK : 1); station.camera.updateProjectionMatrix();
  }
  const t = $('#f-tac'), tb = t.getBoundingClientRect(); t.width = Math.round(tb.width * Math.min(2, devicePixelRatio || 1)); t.height = Math.round(t.width * 0.62);
}
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.1, (now - ui.last) / 1000 || 0); ui.last = now;
  if (told) { const go = Math.min(told.to - told.at, dt * told.rate); if (go > 0) { told.at += go; advance(go, autopilot); } }
  else if (ui.stage === 'run') advance(dt * ui.speed);
  const Fl = ui.run, r = Fl && Fl.last, P = r && ui.stage === 'run' ? perceive(r.body, Fl.body, Fl.p.body) : null;
  ui.phases = sound.update(P, ui.stage === 'run' && Fl ? clamp(Fl.sh.g / 10) : 0, dt);
  if (renderer) {
    const watching = seesOutside(Fl), shown = watching ? outside : station;
    if (outside) outside.update(Fl, FD.scenario, dt * ui.speed);
    if (!watching) updateStation(station, Fl, r, P, dt);
    applyVision($('#b-gl'), $('#b-veil'), watching ? null : P, ui.vision); renderer.render(shown.scene, shown.camera);
    $('#flight').dataset.camera = watching ? 'outside' : 'couch';
  }
  if ((ui.n = (ui.n || 0) + 1) % 3 === 0) { drawTac($('#f-tac'), Fl); instruments(Fl, r);
    const fx = $('#b-fx'); fx.innerHTML = P ? P.active.map(e => `<li><b>${e.label}</b> <span class="cls ${e.cls}">${e.cls}</span><br><span>${e.why}</span></li>`).join('') : '';
    $('#b-clock').textContent = `Simulated time ${mmss(Fl ? Fl.sh.t : 0)}${ui.speed > 1 ? ' · clock ×' + ui.speed + ' (sound stays in real time)' : ''}`; }
}

async function boot() {
  const [hd, fd] = await Promise.all([fetch(HUMAN).then(r => r.json()), fetch(FLIGHT).then(r => r.json())]);
  H = init(hd); FD = initFlight(fd);
  const n = journeyStack().length, opt = $('#f-body option[value=journey]');
  opt.textContent = n ? `The Burn Stack you built in The Burn (${n} of 7)` : 'The Burn Stack from The Burn (none fitted yet)';
  if (n) $('#f-body').value = 'journey';
  const tog = (id, key, fn) => { const b = $(id); b.setAttribute('aria-pressed', String(ui[key])); b.onclick = () => { ui[key] = !ui[key]; if (fn) ui[key] = fn(ui[key]); b.setAttribute('aria-pressed', String(ui[key])); }; };
  tog('#t-sound', 'sound', on => sound.enable(on)); tog('#t-voice', 'voice', on => voice.enable(on)); tog('#t-vision', 'vision'); tog('#t-motion', 'motion');
  $('#t-speed').onclick = e => { ui.speed = ui.speed === 1 ? 4 : 1; e.target.setAttribute('aria-pressed', String(ui.speed > 1)); };
  $('#f-go').onclick = () => start(); $('#f-skip').onclick = () => start(true);
  try {
    THREE = await import('three');
    renderer = new THREE.WebGLRenderer({ canvas: $('#b-gl'), antialias: true, powerPreference: 'high-performance' });
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.15; station = buildStation();
    const [{ buildOutside }, shape] = await Promise.all([import('./flight-outside.js'), fetch(SHIP_SHAPE).then(r => r.json())]);
    outside = buildOutside(shape.geometry);
  } catch (e) { renderer = null; $('#flight').dataset.view = 'none'; ui.failed = String(e); }
  for (const b of $$('#f-views button')) b.onclick = () => { ui.view = b.value; for (const o of $$('#f-views button')) o.setAttribute('aria-pressed', String(o === b)); };
  addEventListener('resize', resize); resize();
  say(`Approach to the station, 2 km/s. Choose the ship, the body you fly it with, and where you are when the alarm sounds. Then start the approach.${n ? ` Your Burn Stack from The Burn is loaded: ${n} of 7 Burnmods.` : ''}`);
  ui.last = performance.now(); requestAnimationFrame(frame);
  window.__flight = { ready: true, runCase, ui, start, decide, extend, cut, advance, finish, data: FD, tell, look,
    tellFreely: () => { told = null; look(false); ui.run = null; ui.skip = false; ui.stage = 'setup'; ui.view = 'follow'; }, failed: ui.failed || null };
}
boot();
