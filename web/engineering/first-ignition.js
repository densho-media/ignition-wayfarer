// First Ignition, played from couch 4 (engineering/first-ignition/, tools/story_first_ignition.py). A CANDIDATE scenario on the ship as
// published: the hub common-mode runaway of lab/studies/first-ignition-d/ship.py (each lattice held at saturation at constant exhaust
// velocity, F = 2P/ve), heat as sigma T^4 on the radiator area left. Timing of the event and of people is PROTOTYPE (first_ignition.json "play").
import { init } from './human-model.js';
import { couchParts, panoTurn, couchEye, archGroup, stationFov, crewFigure } from './couch-scene.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const G0 = 9.80665, DAY = 86400;
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const PANO = '../couch_pano.webp', PLAY = 'first_ignition.json', HUMAN = '../human-g/human_g.json', ALL = '../../simulations/';   // relative to the page (engineering/first-ignition/)
let THREE, renderer, D, H, S;
const ui = { warp: 1, paused: false, sim: null, sig: '', last: 0, drawn: 0 };

// ---------------------------------------------------------------- the plant and the heat: one step function for page and check
const CREW = () => D.crew;
export function newSim(o = {}) {
  const P = D.plant;
  return { t: 0, lit: o.exact ? 0 : null, exact: !!o.exact, m: P.departure_t * 1e3, v: 0, g: 0, T: 0, area: 1, k: [0, 0, 0, 0], B: [0, 0, 0, 0], on: [true, true, true, true],
    said: new Set(), log: [], shutdown: null, diag: null, trip: null, tripped: [false, false], ended: null, v016: null, lastStop: null, peakG: 0, gStart: null };
}
function kOf(Z) {                                   // each live lattice's power, in units of rated
  const P = D.plant, L = D.play;
  if (Z.exact) return P.k_sat;
  if (Z.lit == null) return 0;
  const s = Z.t - Z.lit;
  if (s < L.activate_s) return s / L.activate_s;
  if (s < L.anomaly_s) return 1;
  return 1 + (P.k_sat - 1) * (1 - Math.exp(-(s - L.anomaly_s) / L.climb_tau_s));
}
const canStop = Z => D.plant.ve_m_s * Math.log(Z.m / (D.plant.dry_t * 1e3)) >= Z.v;
const dvLeft = Z => D.plant.ve_m_s * Math.log(Z.m / (D.plant.dry_t * 1e3));

function say(Z, who, text, level = '') {
  Z.log.push({ t: Z.t, who, text, level });
  if (level === 'alert' && ui.sim === Z && ui.warp > 60) setWarp(60);
}
function once(Z, key, who, text, level) { if (Z.said.has(key)) return; Z.said.add(key); say(Z, who, text, level); }

export function step(Z, h) {
  if (Z.ended) return;
  const P = D.plant, L = D.play, kk = kOf(Z), s = Z.lit == null ? -1 : Z.t - Z.lit;
  for (let i = 0; i < 4; i++) { Z.k[i] = Z.on[i] ? kk : 0; Z.B[i] = !Z.on[i] ? 0 : s >= 0 && s < L.activate_s && !Z.exact ? P.field_nominal_T * kk : P.field_nominal_T * Math.pow(Math.max(kk, 0), 0.25); }
  const power = Z.k.reduce((a, v) => a + v, 0) / P.engines, F = 2 * power * P.jet_W / P.ve_m_s, mdot = F / P.ve_m_s, mEnd = P.dry_t * 1e3;
  if (mdot > 0) {
    const dm = Math.min(mdot * h, Z.m - mEnd); Z.v += P.ve_m_s * Math.log(Z.m / (Z.m - dm)); Z.m -= dm;
    if (Z.m <= mEnd + 1) return end(Z, 'empty');
  }
  Z.g = F / Z.m / G0; Z.peakG = Math.max(Z.peakG, Z.g); if (Z.gStart == null && Z.g > 0 && (Z.exact || s >= L.activate_s)) Z.gStart = Z.g;
  const q = power * P.absorbed_W + P.other_hot_W; Z.T = P.hot_T_K * Math.pow(q / (P.hot_capacity_W * Z.area), 0.25);
  if (Z.T > L.cell_loss_above_K) Z.area = Math.max(0.05, Z.area - L.cell_loss_per_h * h / 3600);
  Z.t += h;
  const vc = Z.v / P.c_m_s;
  if (Z.v016 == null && vc >= P.mission_v_c) { Z.v016 = Z.t; say(Z, 'navigator', `${P.mission_v_c} c. That is the mission speed. The drive should have stopped here, and we are still accelerating.`); }
  const stoppable = canStop(Z); if (Z.lastStop === true && !stoppable) say(Z, 'navigator', 'We have passed the point where the tank can still stop us. From here, every hour of burn is a longer way home, or none.', 'alert');
  Z.lastStop = stoppable;
  script(Z, s);
  // the crew's own work: the diagnosis, then the walk to the hub deck
  if (Z.diag && !Z.diag.done) {
    Z.diag.p += h / 3600 / L.diagnose_h;
    if (Z.diag.p >= 1) { Z.diag.done = true; diagnosed(Z); }
  }
  if (Z.trip && (Z.trip.p += h / 3600 / L.hub_trip_h) >= 1) pull(Z, Z.trip.pair);
  if (Z.T >= P.ceiling_K) return end(Z, 'heat');
  if (Z.t >= L.max_days * DAY) return end(Z, 'time');
}

function script(Z, s) {
  const P = D.plant, L = D.play, k = Z.k.find(v => v > 0) || 0;
  if (Z.exact) return;
  if (s >= 0) once(Z, 'lit', 'lattice', 'Lattices conducting. Fields coming up on all four, N1 to N4 tracking together.');
  if (s >= L.activate_s) once(Z, 'rated', 'drive', `Rated power on four engines. ${(P.thrust_N / P.departure_t / 1e3 / G0).toFixed(2)} g, as planned.`);
  if (s >= L.activate_s + 30) once(Z, 'track', 'navigator', 'Trajectory nominal. The way ahead is empty.');
  if (k > 1.05) once(Z, 'hot', 'lattice', `Lattice temperatures are up on all four engines. Fields at ${Math.round(Z.B.find(v => v > 0) || 0)} T and climbing.`);
  if (k > 1.06) once(Z, 'fc1', 'fc', 'All engines within limits.');
  if (k > 1.25) once(Z, 'notplan', 'drive', `That is not the plan. We are at ${k.toFixed(2)} times rated power and the supervisor calls it nominal.`, 'alert');
  if (Z.T > L.heat_warn_K) once(Z, 'heat1', 'lattice', `Hot loop at ${Math.round(Z.T).toLocaleString('en')} K. The design point is ${Math.round(P.hot_T_K).toLocaleString('en')}.`, 'warn');
  if (Z.T > L.heat_warn_K) once(Z, 'fc2', 'fc', 'Thermal within limits.');
  if (Z.T > L.cell_loss_above_K) once(Z, 'cells', 'lattice', `Radiator cells over ${L.cell_loss_above_K.toLocaleString('en')} K. I am isolating them as they fail; every cell I lose makes the rest run hotter.`, 'warn');
  if (k > P.k_sat - 0.01) once(Z, 'sat', 'drive', `All four lattices are at saturation, ${P.field_sat_T} T. They will hold there on their own. Nothing in the physics will bring them down.`);
  if (s >= DAY) once(Z, 'load', 'physician', `${Z.g.toFixed(2)} g. Everyone can walk, sleep and work at this load. The load is not the danger here. The clock is.`);
  if (Z.area < 0.9) once(Z, 'area90', 'lattice', 'Ten per cent of the radiator isolated.', 'warn');
  if (Z.area < 0.7) once(Z, 'area70', 'lattice', 'Thirty per cent of the radiator isolated. The rest is getting hotter faster.', 'alert');
  const week = Math.floor(Z.t / DAY / 7);
  if (week >= 1) once(Z, 'week' + week, 'navigator', `Day ${week * 7}. ${speed(Z.v, P)}, ${Z.g.toFixed(2)} g. The tank ${canStop(Z) ? 'can still stop us' : 'can no longer stop us'}.`, canStop(Z) ? '' : 'warn');
}

// what the crew can do: the buttons of the page call act(); the check calls it from a plan
export function act(Z, what, pair) {
  const L = D.play;
  if (what === 'light' && Z.lit == null) { Z.lit = Z.t; say(Z, 'commander', 'Lighting the drive. Couches locked, everyone down.'); say(Z, 'fc', 'Ignition sequence. Lattice activation.'); }
  else if (what === 'shutdown' && !Z.shutdown && Z.lit != null) {
    Z.shutdown = { t: Z.t }; say(Z, 'commander', 'Flight computer, shut the drive down. All four.'); say(Z, 'fc', 'Shutdown command accepted. Shutdown complete.');
    say(Z, 'drive', `It is not. We are still at ${Z.g.toFixed(2)} g. The dumps were never called.`, 'alert');
  } else if (what === 'diagnose' && Z.shutdown && !Z.diag) {
    Z.diag = { t: Z.t, p: 0, done: false }; say(Z, 'commander', 'Drive and lattice engineers: find out why it will not stop.');
    say(Z, 'lattice', `On it. Give us about ${L.diagnose_h} hours.`);
  } else if (what === 'trip' && Z.diag && Z.diag.done && !Z.trip && !Z.tripped[pair]) {
    const [a, b] = D.plant.pairs[pair]; Z.trip = { pair, t: Z.t, p: 0 };
    say(Z, 'commander', `Send the drive engineer down to the hub deck for the ${a} line. ${a} trips, ${b} follows.`);
  } else if (what === 'force' && !Z.tripped[pair]) pull(Z, pair, true);
}
function diagnosed(Z) {
  say(Z, 'lattice', `Found it. Every engine's trip limits are referenced to the set point and clock the hub sends, and the hub has drifted with its own temperature. Against that reference, ${D.plant.k_sat.toFixed(2)} times rated reads as on plan.`, 'alert');
  say(Z, 'drive', 'The dumps are healthy; nothing calls them. The shutdown went through the same reference. But the manual trip lines on the hub deck go straight to the gates, no software in between.');
  say(Z, 'commander', 'Then someone pulls them by hand. Two lines, one per pair.');
}
function pull(Z, pair, quiet) {
  const [a, b] = D.plant.pairs[pair], ia = +a.slice(1) - 1, ib = +b.slice(1) - 1;
  Z.on[ia] = Z.on[ib] = false; Z.tripped[pair] = true; Z.trip = null;
  if (!quiet) { say(Z, 'drive', `${a} line pulled.`); say(Z, 'fc', `${a} tripped. ${b} tripped by partner link, ${D.plant.partner_lag_s.toFixed(2)} s.`); }
  if (Z.tripped[0] && Z.tripped[1]) { if (!quiet) say(Z, 'navigator', 'All four engines dark. Thrust zero.'); end(Z, 'stopped'); }
  else if (!quiet) say(Z, 'navigator', 'Thrust halved. Two engines still at saturation.');
}
function end(Z, why) {
  if (Z.ended) return;
  if (why === 'stopped') { Z.g = 0; Z.k = [0, 0, 0, 0]; Z.B = [0, 0, 0, 0]; }
  const P = D.plant, dv = dvLeft(Z);
  Z.ended = { why, day: Z.t / DAY, v_c: Z.v / P.c_m_s, propellant_t: Z.m / 1e3 - P.dry_t, dv_left_c: dv / P.c_m_s, can_stop: dv >= Z.v,
    return_c: Math.max(0, dv - Z.v) / P.c_m_s, g_peak: Z.peakG, g_start: Z.gStart, T_K: Z.T, area: Z.area, days_to_0016c: Z.v016 == null ? null : Z.v016 / DAY };
  const e = Z.ended;
  say(Z, 'record', `For the record: ${why === 'stopped' ? 'drive stopped' : why === 'empty' ? 'the tank ran dry' : why === 'heat' ? 'the hot loop reached its ceiling' : 'the record closes'} on day ${e.day.toFixed(1)}, at ${e.v_c.toFixed(4)} c. ` +
    (e.can_stop ? `The tank can still stop us and bring us home at ${e.return_c.toFixed(4)} c.` : 'The tank cannot stop us.'), e.can_stop ? '' : 'alert');
}

// a whole run without the page, for the check and for a visitor's "what if" (plan: {exact, light_s, shutdown_day, trips: [[day, pair]], force: [[day, pair]]})
export function run(plan = {}) {
  const Z = newSim(plan), h = plan.h || 20; let i = 0;
  if (!plan.exact) act(Z, 'light');
  while (!Z.ended && i++ < 2e6) {
    const d = Z.t / DAY;
    if (plan.shutdown_day != null && d >= plan.shutdown_day && !Z.shutdown) { act(Z, 'shutdown'); act(Z, 'diagnose'); }
    for (const [day, pair] of plan.trips || []) if (d >= day) act(Z, 'trip', pair);
    for (const [day, pair] of plan.force || []) if (d >= day && !Z.tripped[pair]) act(Z, 'force', pair);
    if (plan.until_day != null && d >= plan.until_day) end(Z, 'time');
    step(Z, h);
  }
  return Z;
}

// ---------------------------------------------------------------- the couch, the room and the drive display
const mat = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.75, metalness: 0.05, ...o });
function limb(a, b, r, m) {
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), o = new THREE.Mesh(new THREE.CapsuleGeometry(r, d.length(), 6, 14), m);
  o.position.copy(A).addScaledVector(d, 0.5); o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); return o;
}
function ball(rx, ry, rz, m, x, y, z) { const o = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 16), m); o.scale.set(rx, ry, rz); o.position.set(x, y, z); return o; }
function box(w, h, d, m, x, y, z) { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); return o; }

function buildScene() {
  const S = { scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(82, 1, 0.03, 40) }, sc = S.scene;
  sc.background = new THREE.Color('#0A1018');
  const strap = mat('#D8A24A', { roughness: 0.8 });
  const frame = mat('#3A4654', { roughness: 0.55, metalness: 0.5 }), trim = mat(css('--accent') || '#8C83C5', { roughness: 0.6 });
  sc.add(new THREE.HemisphereLight('#B9CCE2', '#1A222C', 1.5));
  const key = new THREE.PointLight('#E6EEF8', 22, 12, 1.4); key.position.set(0.4, 2.2, 0.1); sc.add(key);
  S.warn = new THREE.PointLight('#FFB14A', 0, 7, 1.6); S.warn.position.set(-0.6, 1.4, 1.0); sc.add(S.warn);
  const lap = new THREE.PointLight('#FFE9CF', 2.2, 2.5, 1.5); lap.position.set(0, 0.75, 0.25); sc.add(lap);
  crewFigure(THREE).add(sc, true);
  // the acceleration couch of lab/studies/acceleration-couch (MODEL), the same parts the Blender variant draws; its screen is the display below
  sc.add(couchParts(THREE, H.couch.parts, { shell: mat('#C9CED4', { roughness: 0.5 }), gel: mat('#29384A', { roughness: 0.9 }), pad: mat('#1C2530', { roughness: 0.95 }),
    frame, accent: trim, strap, sensor: mat('#4FB8B2', { roughness: 0.6 }), screen: null }));
  S.screen = document.createElement('canvas'); S.screen.width = 1024; S.screen.height = 528;
  S.tex = new THREE.CanvasTexture(S.screen); S.tex.colorSpace = THREE.SRGBColorSpace;
  const V = couchEye(THREE, H.couch), arch = archGroup(THREE, H.couch, V.eye), A = H.couch.arch; sc.add(arch);
  arch.add(new THREE.Mesh(new THREE.PlaneGeometry(A ? A.size[0] : 0.70, A ? A.size[1] : 0.36), new THREE.MeshBasicMaterial({ map: S.tex, toneMapped: false })));
  if (!A) arch.add(box(0.74, 0.40, 0.05, frame, 0, 0, -0.04));
  new THREE.TextureLoader().load(PANO, tex => { tex.mapping = THREE.EquirectangularReflectionMapping; tex.colorSpace = THREE.SRGBColorSpace; sc.background = tex; sc.backgroundIntensity = 0.85; panoTurn(THREE, sc, false); }, undefined, () => {});
  S.eye = V.eye; S.look = V.look;
  S.camera.position.copy(S.eye); S.camera.up.copy(V.up); S.camera.lookAt(S.look);
  return S;
}

function drawScreen(Z) {
  const c = S.screen.getContext('2d'), W = c.canvas.width, Hh = c.canvas.height, P = D.plant;
  c.fillStyle = '#05080D'; c.fillRect(0, 0, W, Hh);
  const ok = '#7FD39B', warn = '#F2B640', bad = '#FF6B5B', ink = '#DDE7F2', dim = '#7D8A99';
  c.font = '600 22px ui-monospace, monospace'; c.fillStyle = dim; c.fillText('FIJI DRIVE · CANDIDATE TRAINING SIMULATION', 28, 40);
  c.textAlign = 'right'; c.fillText(clock(Z.t), W - 28, 40); c.textAlign = 'left';
  // four lattices: power and field
  for (let i = 0; i < 4; i++) {
    const x = 28 + i * 122, k = Z.k[i], col = !Z.on[i] ? dim : k > 1.05 ? (k > P.k_sat - 0.01 ? bad : warn) : ok;
    c.strokeStyle = '#2A3542'; c.lineWidth = 2; c.strokeRect(x, 70, 96, 300);
    const f = Math.min(1, k / 2); c.fillStyle = col; c.fillRect(x + 4, 366 - f * 292, 88, f * 292);
    c.strokeStyle = ink; c.setLineDash([6, 6]); c.beginPath(); c.moveTo(x, 370 - 150); c.lineTo(x + 96, 370 - 150); c.stroke(); c.setLineDash([]);
    c.fillStyle = ink; c.font = '600 26px ui-monospace, monospace'; c.fillText('N' + (i + 1), x + 26, 404);
    c.font = '20px ui-monospace, monospace'; c.fillStyle = col; c.fillText(Z.on[i] ? `${k.toFixed(2)}×` : 'TRIP', x + 14, 432); c.fillText(`${Math.round(Z.B[i])} T`, x + 14, 458);
  }
  // the ship: acceleration, speed, heat, propellant
  const x0 = 540; c.font = '600 84px ui-monospace, monospace'; c.fillStyle = ink; c.fillText(Z.g.toFixed(2), x0, 150);
  c.font = '600 28px ui-monospace, monospace'; c.fillStyle = dim; c.fillText('g', x0 + 214, 150);
  const rows = [['SPEED', speed(Z.v, P), Z.v / P.c_m_s >= P.mission_v_c ? warn : ink],
    ['HOT LOOP', `${Math.round(Z.T).toLocaleString('en')} K`, Z.T > P.ceiling_K - 100 ? bad : Z.T > D.play.heat_warn_K ? warn : ink],
    ['RADIATOR', `${(Z.area * 100).toFixed(1)} %`, Z.area < 0.95 ? warn : ink],
    ['PROPELLANT', `${Math.max(0, Z.m / 1e3 - P.dry_t).toLocaleString('en', { maximumFractionDigits: 0 })} t`, ink],
    ['CAN STOP', canStop(Z) ? 'YES' : 'NO', canStop(Z) ? ok : bad]];
  c.font = '24px ui-monospace, monospace';
  rows.forEach(([l, v, col], i) => { c.fillStyle = dim; c.fillText(l, x0, 210 + i * 44); c.fillStyle = col; c.textAlign = 'right'; c.fillText(v, W - 28, 210 + i * 44); c.textAlign = 'left'; });
  // the supervisor's line, which keeps saying all is well
  const fc = [...Z.log].reverse().find(e => e.who === 'fc'); c.fillStyle = '#0E1620'; c.fillRect(0, Hh - 52, W, 52);
  c.font = '600 22px ui-monospace, monospace'; c.fillStyle = ok; c.fillText('SUPERVISOR: ' + (fc ? fc.text.toUpperCase() : 'READY. FOUR LATTICES COLD.'), 28, Hh - 18);
  S.tex.needsUpdate = true;
}

// The same display for the steps of the page: only the push of the four engines, the day and whether the ship can still stop.
const LINE_OF_THE_PLAN = 0.5;                       // the planned power fills half of a bar
function drawPlainScreen(Z) {
  const c = S.screen.getContext('2d'), W = c.canvas.width, Hh = c.canvas.height, P = D.plant;
  const ok = '#7FD39B', bad = '#FF6B5B', ink = '#DDE7F2', dim = '#9AA7B6', font = px => `600 ${px}px system-ui, sans-serif`;
  c.fillStyle = '#05080D'; c.fillRect(0, 0, W, Hh);
  const top = 90, foot = 440, plan = foot - (foot - top) * LINE_OF_THE_PLAN;
  c.font = font(34); c.fillStyle = ink; c.fillText('Push of the four engines', 36, 56);
  for (let i = 0; i < 4; i++) {
    const x = 36 + i * 118, h = Math.min(1, Z.k[i] * LINE_OF_THE_PLAN) * (foot - top);
    c.strokeStyle = '#2A3542'; c.lineWidth = 3; c.strokeRect(x, top, 92, foot - top);
    c.fillStyle = Z.k[i] > 1.05 ? bad : ok; c.fillRect(x + 3, foot - h, 86, h);
  }
  c.strokeStyle = ink; c.lineWidth = 4; c.setLineDash([12, 10]); c.beginPath(); c.moveTo(24, plan); c.lineTo(500, plan); c.stroke(); c.setLineDash([]);
  c.fillStyle = dim; c.font = font(30); c.fillText('- - as planned', 36, 492);
  c.fillStyle = dim; c.font = font(34); c.fillText('Day', 560, 56);
  c.fillStyle = ink; c.font = font(150); c.fillText(String(Math.floor(Z.t / DAY)), 552, 200);
  const dark = Z.ended && Z.ended.why === 'stopped', stops = canStop(Z);
  c.font = font(46);
  if (dark) { c.fillStyle = ok; c.fillText('Engines are off', 560, 300); }
  c.fillStyle = stops ? ok : bad; c.fillText(stops ? 'Fuel left to stop' : 'Too little fuel', 560, dark ? 366 : 300); if (!stops) c.fillText('to stop the ship', 560, 356);
  if (Z.lit != null) { c.fillStyle = dim; c.font = font(30); c.fillText('Computer: all is well', 560, 492); }
  S.tex.needsUpdate = true;
}
// One flight for the steps of the page: what the crew does on which day, played from one day to another.
let told = null;
function tell({ from = 0, to = 0, seconds = 5, plan = [] }) {
  restart();
  const Z = ui.sim, orders = [...plan].sort((a, b) => a.day - b.day);
  const until = day => { while (!Z.ended && Z.t < day * DAY) { while (orders.length && orders[0].day * DAY <= Z.t) orders.shift().order(Z); step(Z, Math.min(20, day * DAY - Z.t)); } };
  told = { until, day: from, to, rate: (to - from) / seconds };
  until(matchMedia('(prefers-reduced-motion: reduce)').matches ? (told.day = to) : from);
}
function look(close) { S.close = close; resize(); }
const CLOSE_LOOK = 0.55;

// ---------------------------------------------------------------- the page
const speed = (v, P) => v / P.c_m_s < 0.001 ? `${Math.round(v / 1e3).toLocaleString('en')} km/s` : `${(v / P.c_m_s).toFixed(4)} c`;
const clock = t => { const d = Math.floor(t / DAY), s = t - d * DAY; return `T+ ${d ? d + 'd ' : ''}${String(Math.floor(s / 3600)).padStart(2, '0')}:${String(Math.floor(s / 60) % 60).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`; };
const esc = s => String(s).replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
function setWarp(w) { ui.warp = w; $$('#ig-warp button[value]').forEach(b => b.setAttribute('aria-pressed', String(+b.value === w))); }

function actions(Z) {
  const out = [];
  if (Z.ended) out.push(['again', 'Fly it again', '']);
  else if (Z.lit == null) out.push(['light', 'Light the drive', '']);
  else {
    const noticed = Z.said.has('notplan');
    if (noticed && !Z.shutdown) out.push(['shutdown', 'Order the shutdown', '']);
    if (Z.shutdown && !Z.diag) out.push(['diagnose', 'Find out why it did not stop', '']);
    if (Z.diag && Z.diag.done) D.plant.pairs.forEach((p, i) => { if (!Z.tripped[i]) out.push([`trip${i}`, Z.trip && Z.trip.pair === i ? `On the way to the ${p[0]} line (${Math.round(Z.trip.p * 100)} %)` : `Pull the ${p[0]} line`, Z.trip ? 'off' : '']); });
  }
  return out;
}
function render(Z) {
  const P = D.plant, list = actions(Z), sig = list.map(a => a.join(':')).join('|');
  if (sig !== ui.sig) {
    ui.sig = sig; $('#ig-actions').innerHTML = list.map(([v, l, st], i) => `<button class="${i && v !== 'again' ? 'secondary' : ''}" value="${v}"${st === 'off' ? ' disabled' : ''}>${esc(l)}</button>`).join(' ');
    $$('#ig-actions button').forEach(b => { b.onclick = () => press(b.value); });
  }
  const diag = Z.diag ? (Z.diag.done ? 'found' : `${Math.round(Z.diag.p * 100)} %`) : '—';
  $('#ig-status').innerHTML = `<dl><div><dt>Acceleration</dt><dd>${Z.g.toFixed(2)} g</dd></div><div><dt>Speed</dt><dd>${speed(Z.v, P)}</dd></div>
    <div><dt>Hot loop</dt><dd>${Math.round(Z.T).toLocaleString('en')} K</dd></div><div><dt>Radiator left</dt><dd>${(Z.area * 100).toFixed(1)} %</dd></div>
    <div><dt>Can still stop</dt><dd class="${canStop(Z) ? 'ok' : 'bad'}">${canStop(Z) ? 'yes' : 'no'}</dd></div><div><dt>Diagnosis</dt><dd>${diag}</dd></div></dl>`;
  if (Z.log.length !== ui.drawn) {
    const C = CREW(); $('#ig-log').innerHTML = Z.log.slice(-40).map(e => `<li class="${e.level}"><span class="t">${clock(e.t).slice(3)}</span> <b>${esc(C[e.who].name)}</b> ${esc(e.text)}</li>`).join('');
    ui.drawn = Z.log.length; const l = $('#ig-log'); l.scrollTop = l.scrollHeight;
  }
  $('#ig-clock').textContent = clock(Z.t);
  $('#ig').dataset.phase = Z.ended ? 'ended' : Z.lit == null ? 'ready' : Z.shutdown ? 'failed' : 'burn';
  if (Z.ended && !$('#ig-outcome').dataset.done) outcome(Z);
}
function outcome(Z) {
  const e = Z.ended, st = D.study, el = $('#ig-outcome'); el.dataset.done = '1';
  const head = { stopped: 'You stopped the drive', empty: 'The tank ran dry', heat: 'The radiators gave out first', time: 'The record closes' }[e.why];
  el.innerHTML = `<h2>${head} on day ${e.day.toFixed(1)}</h2>
  <dl class="ig-sum"><div><dt>Speed</dt><dd>${e.v_c.toFixed(4)} c</dd></div><div><dt>Peak load</dt><dd>${e.g_peak.toFixed(2)} g</dd></div>
  <div><dt>Propellant left</dt><dd>${Math.round(e.propellant_t).toLocaleString('en')} t</dd></div><div><dt>Can stop</dt><dd>${e.can_stop ? 'yes' : 'no'}</dd></div>
  <div><dt>Home at</dt><dd>${e.can_stop ? e.return_c.toFixed(4) + ' c' : '—'}</dd></div><div><dt>Radiator left</dt><dd>${(e.area * 100).toFixed(1)} %</dd></div></dl>
  <p>${e.can_stop ? 'The ship can still turn, stop and come home on what is left in the tank.' : `After about day ${st.latest_stop_day.toFixed(0)} the tank cannot stop the ship any more: what is left only bends the way out.`}</p>
  <p>Each engine of the ship keeps its own trip reference for this reason: the hub can order a shutdown, but it cannot tell four engines at once that all is well.</p>
  <p class="meta"><span class="cls CANDIDATE">CANDIDATE</span> a what-if on the ship's published numbers, not part of the official design and not a forecast.</p>
  <p><button value="again" class="secondary">Fly it again</button> <a href="${ALL}">All simulations</a></p>`;
  el.querySelector('button').onclick = () => press('again');
}
function press(v) {
  const Z = ui.sim;
  if (v === 'again') return restart();
  if (v.startsWith('trip')) return act(Z, 'trip', +v.slice(4));
  act(Z, v); if (v === 'light') setWarp(1);
}
function restart() { ui.sim = newSim(); ui.sig = ''; ui.drawn = -1; const o = $('#ig-outcome'); o.innerHTML = ''; delete o.dataset.done; setWarp(1); }

function resize() {
  const box = $('#ig-stage').getBoundingClientRect(); if (!renderer || !box.width) return;
  renderer.setPixelRatio(Math.min(box.width < 600 ? 1.5 : 1.75, devicePixelRatio || 1)); renderer.setSize(box.width, box.height, false);
  S.camera.aspect = box.width / box.height; S.camera.fov = stationFov(box.width / box.height) * (S.close ? CLOSE_LOOK : 1); S.camera.updateProjectionMatrix();
}
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.1, (now - ui.last) / 1000 || 0); ui.last = now; const Z = ui.sim;
  if (told) { told.day = Math.min(told.to, told.day + dt * told.rate); told.until(told.day); }
  else if (!ui.paused && !Z.ended) { let left = dt * ui.warp; while (left > 1e-9 && !Z.ended) { const h = Math.min(20, left); step(Z, h); left -= h; } }
  if (S) {
    const s = Z.lit == null ? -1 : Z.t - Z.lit, shake = Z.ended && Z.ended.why === 'stopped' ? 0 : s >= 0 && s < D.play.activate_s ? 0.004 : Z.g > 0 ? 0.0012 * Z.g : 0;
    S.camera.position.copy(S.eye).add(new THREE.Vector3((Math.random() - 0.5) * shake, (Math.random() - 0.5) * shake, 0));
    S.warn.intensity = Z.shutdown && !Z.ended ? 6 * (0.5 + 0.5 * Math.sin(now / 250)) : Z.T > D.play.heat_warn_K ? 3 : 0;
    if (now - (ui.scr || 0) > 100) { (told ? drawPlainScreen : drawScreen)(Z); ui.scr = now; }
    renderer.render(S.scene, S.camera);
  }
  render(Z);
}
async function boot() {
  [D, H] = await Promise.all([fetch(PLAY).then(r => r.json()), fetch(HUMAN).then(r => r.json())]);
  init(H); ui.sim = newSim();
  $$('#ig-warp button[value]').forEach(b => { b.onclick = () => setWarp(+b.value); });
  $('#ig-pause').onclick = e => { ui.paused = !ui.paused; e.target.setAttribute('aria-pressed', String(ui.paused)); e.target.textContent = ui.paused ? 'Resume' : 'Pause'; };
  try {
    THREE = await import('three');
    renderer = new THREE.WebGLRenderer({ canvas: $('#ig-gl'), antialias: true, powerPreference: 'high-performance' });
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.15; S = buildScene();
  } catch (e) { $('#ig').dataset.view = 'none'; ui.failed = String(e); }
  addEventListener('resize', resize); resize(); ui.last = performance.now(); requestAnimationFrame(frame);
  window.__ignite = { ready: true, ui, run, act, step, newSim, press, setWarp, tell, look, tellFreely: () => { told = null; restart(); }, data: D };
}
boot();
