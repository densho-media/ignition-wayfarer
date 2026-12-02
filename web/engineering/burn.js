// Experience · The Burn (engineering/burn/): the first Burn Cascade chapter, lung and Breath Mod, as one loop:
// experience the load in a Wayfarer couch, reach the limit, look inside the chest, meet the Burnmod, fly again, compare.
// The body is human-model.js (mirror of lab/studies/human-acceleration/model.py, parameters from ../human-g/human_g.json);
// what is seen and heard comes from senses.js. three.js loads when the page starts the scene; the page text reads without it.
// The 3D station and the anatomy are generated here (no model file): ILLUSTRATIVE geometry, SIM numbers.
import { init, params, newState, step, hold, envelope } from './human-model.js';
import { perceive, applyVision, Sound, Voice } from './senses.js';
import { buildAnatomy } from './anatomy.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const ease = t => t * t * (3 - 2 * t);
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const DATA = '../human-g/human_g.json', ENG = '../human-g/';   // relative to the page (engineering/burn/), not to this script
const RUN = { g: 6, base: 0.6, onset: 0.5, lead: 4 };            // the research load of this chapter: cruise, then 0.5 G/s up to 6 G
const mmss = t => `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(Math.floor(t % 60)).padStart(2, '0')}`;

let D, K, THREE, OrbitControls, renderer, station, anatomy, controls;
const ui = { stage: 'intro', sound: false, voice: false, vision: true, motion: !matchMedia('(prefers-reduced-motion: reduce)').matches,
  run: null, results: {}, mods: [], view: 'station', raf: 0, last: 0, said: new Set(), anat: { load: 1, mod: 0, t: 0 }, phases: { beat: 0, breath: 0 }, trace: [] };
const sound = new Sound(), voice = new Voice();

// ---- the guide ----
function say(html, actions = []) {
  $('#b-line').innerHTML = html; voice.say(html);
  const box = $('#b-actions'); box.innerHTML = '';
  for (const [label, fn, kind] of actions) { const b = document.createElement('button'); b.className = kind === 'quiet' ? 'secondary' : 'button'; b.textContent = label; b.onclick = fn; box.append(b); }
}
function once(key, html) { if (ui.said.has(key)) return; ui.said.add(key); say(html, [['Skip ahead', skip, 'quiet']]); }
function setStage(s) {
  ui.stage = s; $('#burn').dataset.stage = s;
  const order = ['intro', 'burn1', 'limit', 'anatomy', 'discovery', 'fit', 'burn2', 'compare'], step = { intro: 0, burn1: 0, limit: 1, anatomy: 1, discovery: 2, fit: 2, burn2: 3, compare: 4 }[s];
  $$('#b-steps li').forEach((li, i) => { li.dataset.on = i === step ? 'now' : i < step ? 'done' : ''; });
  if (window.wos && window.wos.scenario) window.wos.scenario({ label: `${ui.mods.length ? 'Breath' : 'Natural'} · ${RUN.g} G`, class: 'SIM' });
  return order.indexOf(s);
}

// ---- three.js helpers ----
const mat = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.75, metalness: 0.05, ...o });
function limb(a, b, r, m) {                                      // a capsule from point a to point b
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), g = new THREE.CapsuleGeometry(r, d.length(), 6, 14);
  const o = new THREE.Mesh(g, m); o.position.copy(A).addScaledVector(d, 0.5); o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); return o;
}
function box(w, h, d, m, x, y, z) { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); return o; }
function ball(rx, ry, rz, m, x, y, z, seg = 28) { const o = new THREE.Mesh(new THREE.SphereGeometry(1, seg, Math.round(seg * 0.7)), m); o.scale.set(rx, ry, rz); o.position.set(x, y, z); return o; }

// ---- the burn station: you lie on couch 4, bow above you, the load presses you into the couch (y = toward the bow, feet toward +z) ----
function buildStation() {
  const S = { scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(74, 1, 0.03, 40), t: 0 };
  const sc = S.scene; sc.background = new THREE.Color('#0A1018'); sc.fog = new THREE.Fog('#0A1018', 7, 18);
  const suit = mat('#8E98A6', { roughness: 0.92 }), suitDark = mat('#59626F', { roughness: 0.9 }), trim = mat(css('--accent') || '#8C83C5', { roughness: 0.6 });
  const pad = mat('#1C2530', { roughness: 0.95 }), frame = mat('#3A4654', { roughness: 0.55, metalness: 0.5 }), hull = mat('#27313D', { roughness: 0.8, metalness: 0.2, side: THREE.BackSide });
  const glove = mat('#2A2F37', { roughness: 0.85 }), strap = mat('#D8A24A', { roughness: 0.8 });
  sc.add(new THREE.HemisphereLight('#B9CCE2', '#1A222C', 1.5));
  S.key = new THREE.PointLight('#E6EEF8', 22, 12, 1.4); S.key.position.set(0.4, 2.2, 0.1); sc.add(S.key);
  S.warn = new THREE.PointLight('#FFB14A', 0, 7, 1.6); S.warn.position.set(-0.6, 1.4, 1.0); sc.add(S.warn);
  const fill = new THREE.PointLight('#8FA6C8', 8, 8, 1.6); fill.position.set(-1.2, 0.9, 0.9); const lap = new THREE.PointLight('#FFE9CF', 2.2, 2.5, 1.5); lap.position.set(0, 0.75, 0.25); sc.add(lap); sc.add(fill);
  // the body you are in
  const me = S.me = new THREE.Group(); sc.add(me);
  S.chest = ball(0.215, 0.135, 0.25, suit, 0, 0.09, -0.13); me.add(S.chest);
  me.add(ball(0.19, 0.115, 0.2, suit, 0, 0.07, 0.2));
  for (const sx of [-1, 1]) {
    me.add(limb([sx * 0.11, 0.1, 0.36], [sx * 0.135, 0.5, 0.74], 0.075, suit), limb([sx * 0.135, 0.5, 0.74], [sx * 0.13, 0.27, 1.2], 0.06, suit));
    me.add(box(0.11, 0.13, 0.26, suitDark, sx * 0.13, 0.31, 1.3), ball(0.062, 0.062, 0.062, trim, sx * 0.135, 0.5, 0.74, 14));
    me.add(limb([sx * 0.25, 0.1, -0.24], [sx * 0.345, 0.085, 0.07], 0.052, suit), limb([sx * 0.345, 0.085, 0.07], [sx * 0.31, 0.15, 0.36], 0.044, suit));
    const hand = new THREE.Group(); hand.position.set(sx * 0.31, 0.175, 0.41);
    hand.add(box(0.085, 0.05, 0.1, glove, 0, 0, 0)); for (let f = 0; f < 4; f++) hand.add(limb([-0.032 + f * 0.021, 0.0, 0.05], [-0.032 + f * 0.021, -0.045, 0.075], 0.011, glove));
    hand.add(limb([sx * -0.045, 0, 0.0], [sx * -0.05, -0.03, 0.06], 0.013, glove)); me.add(hand); (S.hands ||= []).push(hand);
    const stick = new THREE.Group(); stick.position.set(sx * 0.31, 0.07, 0.44); stick.add(limb([0, 0, 0], [0, 0.12, 0], 0.017, frame), ball(0.026, 0.026, 0.026, trim, 0, 0.14, 0, 12)); sc.add(stick); (S.sticks ||= []).push(stick);
    sc.add(box(0.17, 0.09, 0.66, pad, sx * 0.37, 0.01, 0.18), box(0.2, 0.05, 0.4, frame, sx * 0.39, -0.05, 0.3));
    me.add(limb([sx * 0.105, 0.2, -0.36], [sx * 0.02, 0.232, -0.04], 0.021, strap));      // shoulder straps to the buckle
  }
  me.add(limb([-0.2, 0.15, 0.17], [0.2, 0.15, 0.17], 0.021, strap));
  const buckle = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.02, 20), frame); buckle.position.set(0, 0.235, -0.03); me.add(buckle);
  // the couch
  sc.add(box(0.62, 0.08, 1.05, pad, 0, -0.07, 0.0), box(0.5, 0.08, 0.5, pad, 0, 0.12, 1.2), box(0.74, 0.1, 1.9, frame, 0, -0.17, 0.35));
  for (const sx of [-1, 1]) sc.add(box(0.06, 0.2, 0.34, pad, sx * 0.17, 0.3, -0.52));       // head bolsters at the edge of the view
  // the instrument arch above the chest
  S.screen = document.createElement('canvas'); S.screen.width = 1024; S.screen.height = 448;
  S.tex = new THREE.CanvasTexture(S.screen); S.tex.colorSpace = THREE.SRGBColorSpace;
  const panel = new THREE.Mesh(new THREE.PlaneGeometry(0.96, 0.42), new THREE.MeshBasicMaterial({ map: S.tex, toneMapped: false }));
  const arch = new THREE.Group(); arch.position.set(0, 0.84, 0.3); arch.up.set(0, 0.25, -1); arch.lookAt(0, 0.3, -0.5); sc.add(arch);
  arch.add(panel, box(1.06, 0.5, 0.05, frame, 0, 0, -0.04));
  for (const sx of [-1, 1]) { sc.add(limb([sx * 0.47, -0.05, 0.5], [sx * 0.56, 0.84, 0.36], 0.028, frame)); arch.add(box(0.12, 0.34, 0.04, pad, sx * 0.62, 0, 0.0)); }
  for (let i = 0; i < 5; i++) { const led = new THREE.Mesh(new THREE.CircleGeometry(0.012, 12), new THREE.MeshBasicMaterial({ color: i < 3 ? '#7FD39B' : '#3A4654' })); led.position.set(-0.62, 0.12 - i * 0.06, 0.022); arch.add(led); }
  // the plumb tag: a card on a cord. It hangs along the load, straight toward the engine, and swings faster as the load rises
  S.tag = new THREE.Group(); S.tag.position.set(0.62, 0.8, 0.42); sc.add(S.tag);
  S.tag.add(limb([0, 0, 0], [0, -0.2, 0], 0.003, frame), box(0.07, 0.1, 0.004, mat('#E7EDF4', { roughness: 0.9 }), 0, -0.25, 0)); S.swing = { a: 0.5, v: 0 };
  // the deck: a round compartment, ribs, the bow bulkhead and hatch above, a ladder that runs along the thrust axis
  const wall = new THREE.Mesh(new THREE.CylinderGeometry(2.7, 2.7, 4.4, 40, 1, true), hull); wall.position.set(0, 1.5, 0.4); sc.add(wall);
  for (let i = 0; i < 6; i++) { const rib = new THREE.Mesh(new THREE.TorusGeometry(2.66, 0.05, 8, 48), frame); rib.rotation.x = Math.PI / 2; rib.position.set(0, -0.5 + i * 0.75, 0.4); sc.add(rib); }
  const top = new THREE.Mesh(new THREE.CircleGeometry(2.7, 40), mat('#222B36', { roughness: 0.85 })); top.rotation.x = Math.PI / 2; top.position.set(0, 3.35, 0.4); sc.add(top);
  const hatch = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.045, 10, 36), frame); hatch.rotation.x = Math.PI / 2; hatch.position.set(0, 3.33, 1.1); sc.add(hatch);
  const lid = new THREE.Mesh(new THREE.CircleGeometry(0.4, 30), mat('#303C4A', { roughness: 0.6, metalness: 0.4 })); lid.rotation.x = Math.PI / 2; lid.position.set(0, 3.335, 1.1); sc.add(lid);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(2.7, 40), mat('#151B23')); floor.rotation.x = -Math.PI / 2; floor.position.set(0, -0.6, 0.4); sc.add(floor);
  for (const sx of [-1, 1]) sc.add(limb([sx * 0.2, -0.6, 2.95], [sx * 0.2, 3.3, 2.95], 0.02, frame));
  for (let i = 0; i < 12; i++) sc.add(limb([-0.2, -0.4 + i * 0.32, 2.95], [0.2, -0.4 + i * 0.32, 2.95], 0.014, frame));
  for (let i = 0; i < 4; i++) { const a = Math.PI * (0.25 + 0.5 * i), strip = box(0.07, 2.6, 0.03, new THREE.MeshBasicMaterial({ color: '#BFD4EA' }), 2.62 * Math.cos(a), 1.6, 0.4 + 2.62 * Math.sin(a)); strip.lookAt(0, 1.6, 0.4); sc.add(strip); (S.strips ||= []).push(strip); }
  // the neighbours: five more couches round the deck, crew lying the same way
  for (const a of [-1.15, -0.55, 0.55, 1.15, 2.2]) {
    const g = new THREE.Group(), r = 1.55; g.position.set(r * Math.sin(a), 0, 0.4 + r * Math.cos(a) - 0.4); g.rotation.y = a;
    g.add(box(0.6, 0.08, 1.7, pad, 0, -0.07, 0.3), ball(0.2, 0.13, 0.25, suit, 0, 0.09, -0.13), ball(0.1, 0.1, 0.11, suitDark, 0, 0.1, -0.5, 16));
    for (const sx of [-1, 1]) g.add(limb([sx * 0.11, 0.1, 0.36], [sx * 0.135, 0.5, 0.74], 0.075, suit), limb([sx * 0.135, 0.5, 0.74], [sx * 0.13, 0.27, 1.2], 0.06, suit));
    sc.add(g);
  }
  S.camera.position.set(0, 0.3, -0.5); S.camera.up.set(0, 0.25, -1); S.look = new THREE.Vector3(0, 0.72, 0.66); S.camera.lookAt(S.look);
  return S;
}
function drawScreen(S, R) {
  const c = S.screen.getContext('2d'), w = 1024, h = 448, r = R && R.r, g = R ? R.gNow : RUN.base;
  c.fillStyle = '#081019'; c.fillRect(0, 0, w, h);
  c.strokeStyle = '#27405A'; c.lineWidth = 2; c.strokeRect(8, 8, w - 16, h - 16);
  c.fillStyle = '#7F93AA'; c.font = '600 26px system-ui, sans-serif'; c.textBaseline = 'top'; c.fillText('ACCELERATION', 36, 30); c.fillText('COUCH 4 · BURN DECK', 600, 30);
  c.fillStyle = g > 4.5 ? '#FFB14A' : '#DCE8F5'; c.font = '700 150px ui-monospace, monospace'; c.fillText(g.toFixed(1), 30, 70); const gw = c.measureText(g.toFixed(1)).width;
  c.font = '600 54px system-ui, sans-serif'; c.fillText('G', 46 + gw, 150);
  // load bar with the canon ship's own ceiling marked
  const bx = 36, by = 250, bw = 500, bh = 26, top = 8; c.fillStyle = '#16222F'; c.fillRect(bx, by, bw, bh); c.fillStyle = g > 4.5 ? '#FFB14A' : '#6FB6E8'; c.fillRect(bx, by, bw * clamp(g / top), bh);
  c.fillStyle = '#DCE8F5'; c.fillRect(bx + bw * 1.5 / top - 1, by - 8, 3, bh + 16); c.font = '500 20px system-ui, sans-serif'; c.fillStyle = '#7F93AA'; c.fillText("ship's own limit 1.5 G", bx + bw * 1.5 / top + 10, by + bh + 8);
  // the load vector against the body
  const vx = 780, vy = 190; c.strokeStyle = '#7F93AA'; c.lineWidth = 6; c.lineCap = 'round'; c.beginPath(); c.moveTo(vx - 90, vy + 40); c.lineTo(vx + 90, vy + 40); c.stroke();
  c.beginPath(); c.arc(vx - 70, vy + 18, 16, 0, 7); c.moveTo(vx - 50, vy + 22); c.lineTo(vx + 20, vy + 22); c.lineTo(vx + 45, vy - 14); c.lineTo(vx + 80, vy + 22); c.stroke();
  const al = 26 + 60 * clamp(g / top); c.strokeStyle = c.fillStyle = g > 4.5 ? '#FFB14A' : '#6FB6E8'; c.beginPath(); c.moveTo(vx, vy - 30 - al); c.lineTo(vx, vy - 10); c.stroke();
  c.beginPath(); c.moveTo(vx - 14, vy - 22); c.lineTo(vx + 14, vy - 22); c.lineTo(vx, vy); c.fill();
  c.fillStyle = '#7F93AA'; c.font = '500 20px system-ui, sans-serif'; c.fillText('load: chest to back', vx - 86, vy + 58);
  c.font = '600 30px system-ui, sans-serif'; c.fillStyle = '#DCE8F5';
  c.fillText(R ? (R.over ? 'RUN HELD' : g < RUN.g - 0.05 ? 'DRIVE LIT · LOAD RISING' : `HOLDING ${RUN.g} G`) : 'DRIVE AT CRUISE', 36, 330);
  c.fillStyle = '#7F93AA'; c.font = '500 24px ui-monospace, monospace'; c.fillText(R ? `T+ ${mmss(R.s.t)}   clock ×${R.speed}` : 'T+ 00:00', 36, 378);
  if (r && r.capability < 0.62) { c.fillStyle = '#FF6B5E'; c.font = '700 30px system-ui, sans-serif'; c.fillText('CREW CAPABILITY LOW', 600, 330); }
  c.fillStyle = '#5B6E84'; c.font = '500 20px system-ui, sans-serif'; c.fillText('TRAINING SIMULATION · research load', 600, 378);
  S.tex.needsUpdate = true;
}
function updateStation(S, R, P, dt) {
  S.t += dt; const g = R ? R.gNow : RUN.base, thrust = clamp(g / RUN.g), ph = ui.phases;
  const depth = P ? P.breath.depth : 1, lift = Math.sin(2 * Math.PI * ph.breath - 0.6);
  S.chest.scale.y = 0.135 * (1 + 0.075 * depth * lift - 0.05 * clamp((g - 1) / 9));        // your own chest: shallower and faster under load
  const sink = ui.motion ? 0.022 * clamp((g - 1) / 8) : 0, shake = ui.motion ? 0.0012 * thrust : 0;   // the couch pad gives; the structure hums
  S.camera.position.set(shake * Math.sin(S.t * 71), 0.3 - sink + shake * Math.sin(S.t * 93), -0.5); S.camera.lookAt(S.look);
  S.me.position.y = -sink * 0.8;
  const k = 9.81 * Math.max(0.05, g) / 0.25; S.swing.v += (-k * Math.sin(S.swing.a) - 0.9 * S.swing.v) * Math.min(dt, 0.03); S.swing.a += S.swing.v * Math.min(dt, 0.03);
  if (ui.motion) S.swing.v += 0.6 * thrust * (Math.sin(S.t * 31) * 0.5) * dt;
  S.tag.rotation.z = S.swing.a;
  const heavy = P ? P.heavy : 0; S.hands.forEach((h, i) => { h.rotation.z = ui.motion ? 0.03 * heavy * Math.sin(S.t * 17 + i) : 0; });
  const alarm = R && R.r ? clamp((0.7 - R.r.capability) / 0.25) : 0; S.warn.intensity = 9 * alarm * (0.6 + 0.4 * Math.sin(S.t * 5)); S.key.intensity = 22 - 8 * alarm;
  if ((S.n = (S.n || 0) + 1) % 4 === 0) drawScreen(S, R);
}

// ---- the anatomy (anatomy.js): your chest on the couch. The numbers (oxygen, breathing) are the model's; the geometry is ILLUSTRATIVE ----
// closed share of the lung and steady oxygen at load g, from the model's own saturation law (step(): satSS)
function lungState(g, modded) {
  const b = params(modded ? ['breath'] : []).body, gCh = Math.max(1, g), sat = Math.max(20, b.sat_rest - b.sat_a * Math.pow(gCh - 1, b.sat_n));
  return { sat, closed: clamp((b.sat_rest - sat) / 38), vc: clamp(1 - (gCh - 1) / b.vc_k), rr: b.rr_rest + 3.2 * (gCh - 1) };
}
function updateAnatomy(A, dt) {
  const a = ui.anat; a.t += dt; a.mod += ((ui.mods.length ? 1 : 0) - a.mod) * Math.min(1, dt * 1.6);
  const L0 = lungState(a.load, false), L1 = lungState(a.load, true), mix = (x, y) => lerp(x, y, a.mod), closed = mix(L0.closed, L1.closed);
  a.sat = mix(L0.sat, L1.sat); a.rr = L0.rr; a.closed = closed;
  A.update({ t: a.t, load: a.load, mod: a.mod, closed, vc: mix(L0.vc, L1.vc), rr: a.rr, hr: 60 + 15 * (a.load - 1), sat: a.sat, cut: a.cut || 0, explode: a.explode || 0 }, dt, controls);
  $('#a-sat').textContent = `${Math.round(a.sat)} %`; $('#a-closed').textContent = `${Math.round(closed * 100)} %`; $('#a-rr').textContent = `${Math.round(a.rr)} a minute`;
  $('#a-load-o').textContent = `${a.load.toFixed(1)} G`;
}

// ---- living instruments: one strip of traces drawn from the same state the sound plays ----
function drawInstruments(R, P) {
  const cv = $('#b-inst'), box = cv.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1); if (!box.width) return;
  if (cv.width !== Math.round(box.width * dpr)) { cv.width = Math.round(box.width * dpr); cv.height = Math.round(box.height * dpr); }
  const c = cv.getContext('2d'), w = box.width, h = box.height; c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, w, h);
  const r = R && R.r, b = R ? R.p.body : D.body, cols = w < 560 ? 2 : 6, rows = Math.ceil(6 / cols), cw = w / cols, chh = h / rows;
  const font = css('--font') || 'system-ui', ink = css('--ink-strong') || '#E7EDF4', muted = css('--muted') || '#8A9BB0', bad = css('--bad') || '#FF6B5E', good = css('--good') || '#7FD39B', info = css('--info') || '#6FB6E8';
  ui.trace.push({ beat: ui.phases.beat, breath: ui.phases.breath, depth: P ? P.breath.depth : 1, hr: r ? r.hr : b.hr_rest }); if (ui.trace.length > 160) ui.trace.shift();
  const tile = (i, label, value, unit, kind, warn, drawFn) => {
    const x = (i % cols) * cw, y = Math.floor(i / cols) * chh; c.save(); c.translate(x, y);
    c.fillStyle = muted; c.font = `500 11px ${font}`; c.textBaseline = 'top'; c.textAlign = 'left'; c.fillText(label, 10, 6);
    c.fillStyle = warn ? bad : ink; c.font = `600 22px ${css('--mono') || 'ui-monospace'}`; c.fillText(value, 10, 20); const vw = c.measureText(value).width;
    c.fillStyle = muted; c.font = `500 11px ${font}`; c.fillText(unit, 14 + vw, 30);
    c.fillStyle = kind === 'index' ? '#A99BE0' : muted; c.fillText(kind === 'index' ? 'model index' : 'modelled quantity', 10, chh - 16);
    if (drawFn) { c.beginPath(); c.rect(cw * 0.5, 4, cw * 0.5 - 8, chh - 22); c.clip(); drawFn(cw * 0.5, 6, cw * 0.5 - 10, chh - 28); }
    c.restore();
  };
  const wave = (key, shape, color) => (x, y, ww, hh) => { c.strokeStyle = color; c.lineWidth = 1.6; c.beginPath(); ui.trace.forEach((q, i) => { const px = x + ww * i / 160, py = y + hh / 2 - hh * 0.42 * shape(q); i ? c.lineTo(px, py) : c.moveTo(px, py); }); c.stroke(); };
  const pulse = q => { const p = q.beat; return p < 0.06 ? p / 0.06 : p < 0.12 ? 1 - (p - 0.06) / 0.03 : p < 0.2 ? -0.35 + (p - 0.12) * 4.4 : p > 0.32 && p < 0.5 ? 0.22 * Math.sin(Math.PI * (p - 0.32) / 0.18) : 0; };
  const bar = (v, color) => (x, y, ww, hh) => { c.fillStyle = css('--line') || '#223040'; c.fillRect(x, y + hh / 2 - 4, ww, 8); c.fillStyle = color; c.fillRect(x, y + hh / 2 - 4, ww * clamp(v), 8); };
  const sat = r ? r.sat : b.sat_rest, cap = r ? r.capability : 1, fb = R ? R.s.F.breath : 0;
  tile(0, 'Heart rate', String(Math.round(r ? r.hr : b.hr_rest)), '/min', 'q', r && r.hr > 0.9 * b.hr_max, wave('beat', pulse, bad));
  tile(1, 'Breathing', String(Math.round(r ? r.rr : b.rr_rest)), '/min', 'q', r && r.vc < 0.5, wave('breath', q => q.depth * Math.sin(2 * Math.PI * q.breath - 0.6), info));
  tile(2, 'Blood oxygen', String(Math.round(sat)), '%', 'q', sat < 90, bar((sat - 50) / 50, sat < 90 ? bad : good));
  tile(3, 'Pressure at the eye', String(Math.round(r ? r.p_eye : 115)), 'mmHg', 'q', r && r.p_eye < b.p_greyout, bar((r ? r.p_eye : 115) / 130, info));
  tile(4, 'Breathing-muscle reserve', String(Math.round(100 * (1 - clamp(fb)))), '%', 'index', fb > 0.6, bar(1 - fb, fb > 0.6 ? bad : good));
  tile(5, 'Can do the job', String(Math.round(cap * 100)), '%', 'index', cap < K.OPERATE_CAP + 0.1, bar(cap, cap < K.OPERATE_CAP + 0.1 ? bad : good));
}

// ---- the run ----
function startRun(second) {
  ui.mods = second ? ['breath'] : []; ui.said.clear();
  const p = params(ui.mods), h = hold(p, RUN.g, 90);
  ui.run = { p, s: newState(), r: null, gNow: RUN.base, over: null, speed: 1, second, limit: h.operate, prev: ui.results.natural ? ui.results.natural.t : null };
  setStage(second ? 'burn2' : 'burn1'); show('station');
  say(second ? 'Same couch, same burn. This time your lungs are built for it.' : 'Drive is lit. The load is coming on. Breathe normally.', [['Skip ahead', skip, 'quiet']]);
}
function gAt(t) { return t < RUN.lead ? RUN.base : Math.min(RUN.g, RUN.base + (t - RUN.lead) * RUN.onset); }
function advance(dtReal) {
  const R = ui.run; if (!R || R.over) return;
  const held = R.s.t - (RUN.lead + (RUN.g - RUN.base) / RUN.onset);             // seconds at full load
  R.speed = held < 6 ? 1 : R.second && R.prev && R.s.t > R.prev + 20 ? 96 : 16;   // real time through the onset, then a compressed clock, always shown
  let dt = dtReal * R.speed; const sub = Math.max(0.1, dt / 30);
  while (dt > 1e-6 && !R.over) {
    const d = Math.min(sub, dt); dt -= d; R.gNow = gAt(R.s.t); R.r = step(R.p, R.s, R.gNow, 90, d);
    if (R.r.capability < K.OPERATE_CAP || !R.s.conscious || R.s.t >= 3600) R.over = { t: R.s.t, why: R.r.worst_channel, conscious: R.s.conscious };
  }
  const r = R.r, g = R.gNow;
  if (g >= 3 && g < RUN.g) once('3g', `Three G. Try to lift your arm. You can't: it weighs ${Math.round(4 * g)} kilograms. Wrist and fingers still work.`);
  if (!R.second) {
    if (held > 2) once('6g', `${RUN.g} G. Your eyes are clear and your heart is keeping up. Listen to your breathing.`);
    if (r.sat < 91) once('sat', 'Blood oxygen is dropping. You are breathing faster and getting less out of it.');
    if (R.s.F.breath > 0.45) once('fat', `Every breath lifts ${RUN.g} times the weight of your chest. Those muscles are running out.`);
  } else {
    if (held > 2) once('6g2', `${RUN.g} G again. Look at your oxygen: it is holding.`);
    if (R.prev && R.s.t > R.prev) once('past', `This is where you stopped last time, at ${mmss(R.prev)}. Keep going.`);
  }
  if (R.over) endRun();
}
function endRun() {
  const R = ui.run; sound.quiet(); ui.results[R.second ? 'breath' : 'natural'] = { t: R.over.t, why: R.over.why, sat: R.r.sat, hr: R.r.hr };
  if (!R.second) { setStage('limit');
    say(`I'm holding the run at ${mmss(R.over.t)}. You are awake and you can see, but you can no longer do your job, and in two more minutes you would pass out. Nothing failed in your eyes or your heart. Let me show you where it failed.`, [['Look inside', toAnatomy]]);
  } else { setStage('compare'); compare(); }
}
function skip() { const R = ui.run; if (!R || R.over) return; let n = 0; while (!R.over && n++ < 400000) { R.gNow = gAt(R.s.t); R.r = step(R.p, R.s, R.gNow, 90, 0.5); if (R.r.capability < K.OPERATE_CAP || !R.s.conscious || R.s.t >= 3600) R.over = { t: R.s.t, why: R.r.worst_channel, conscious: R.s.conscious }; } endRun(); }

// ---- understand, engineer ----
function toAnatomy() {
  setStage('anatomy'); show('anatomy'); ui.anat.load = 1; $('#a-load').value = 1; ui.anat.step = 0; anatomyStep();
}
const ANAT = [
  ['This is your chest, lying on the couch, at rest. Blue is air, red is blood. They meet across the whole lung, and the blood leaves bright.', 1],
  [`Now the burn. The load pushes everything toward your back. Blood sinks to the back of the lung, and the back of the lung is squeezed shut. The blood goes where the air isn't, and leaves dark.`, RUN.g],
  [`And the muscles that breathe for you are lifting a chest wall that weighs ${RUN.g} times as much, twice as often. That is what gave out. Drag the load yourself, then tell me what you would change.`, RUN.g],
];
function anatomyStep() {
  const i = ui.anat.step, [text, load] = ANAT[i]; ui.anat.goal = load;
  say(text, i < ANAT.length - 1 ? [['Next', () => { ui.anat.step++; anatomyStep(); }]] : [['What do we do about it?', toDiscovery]]);
}
function toDiscovery() {
  setStage('discovery'); const M = D.mods.breath;
  $('#b-cards').innerHTML = `<article><p class="eyebrow">Nature already does half of it <span class="cls MEASURED">MEASURED</span></p><p>A bird's lung does not inflate. It is a rigid block of fine tubes; air sacs around it do the pumping, and air flows through in one direction. Bar-headed geese cross the Himalaya on it. A racehorse's lung capillaries take pressures that would burst ours.</p></article>
<article><p class="eyebrow">${M.source}, about year ${M.year} <span class="cls FICTION">FICTION</span></p><p>The first Burnmod came out of the ${M.source} Wild Zone: Seed-grown tissue that builds partitions inside a living lung and keeps them alive. It is grown, not implanted. There is no metal in it.</p></article>
<article><p class="eyebrow">What changes <span class="cls FICTION">FICTION</span></p><p>${M.how}</p><p class="meta">Price: ${M.cost}</p></article>`;
  say('Birds solved half of this long ago: a lung that stays open because it is stiff, with the pumping done elsewhere. We learned to grow that into a person.', [['Fit the Breath Mod', fit]]);
}
function fit() {
  setStage('fit'); ui.mods = ['breath']; ui.anat.goal = RUN.g;
  say('Watch the lung. Small stiff compartments, each with its own blood supply and a valve. A second sheet of slow muscle under the diaphragm. Blood is now sent only where there is air. Compare the two yourself, then fly the same burn again.',
    [['Fly the same burn again', () => startRun(true)], ['Natural lung', () => { ui.mods = []; }, 'quiet'], ['Breath Mod', () => { ui.mods = ['breath']; }, 'quiet']]);
}
function compare() {
  const a = ui.results.natural, b = ui.results.breath, M = D.mods.breath, capped = b.t >= 3599;
  $('#b-compare').innerHTML = `<h3>The same ${RUN.g} G burn, twice</h3>
<div class="cmp"><div><span>Natural lung</span><b>${mmss(a.t)}</b><i style="width:${Math.max(4, 100 * a.t / b.t)}%"></i><small>stopped by breathing · oxygen ${Math.round(a.sat)} %</small></div>
<div><span>With the Breath Mod</span><b>${capped ? 'over 60:00' : mmss(b.t)}</b><i class="mod" style="width:100%"></i><small>${capped ? 'no limit inside the hour' : `stopped by ${b.why === 'heart' ? 'the heart' : D.channels[b.why].limit.toLowerCase()}`} · oxygen ${Math.round(b.sat)} %</small></div></div>
<p class="meta">Minutes of useful work at ${RUN.g} G, lying on the couch, in the model. The breathing clock is fitted to centrifuge runs; the heart clock is an estimate; the Breath Mod is fiction. Price of the Mod: ${M.cost.toLowerCase()}</p>
<canvas id="b-env" aria-label="Chart: load against the time a person can keep working, natural lung and Breath Mod"></canvas>
<p><a class="button" href="${ENG}">Open the engineering view</a> <button class="secondary" id="b-again">Start over</button></p>`;
  $('#b-again').onclick = () => { ui.results = {}; ui.mods = []; intro(); };
  say(capped ? `An hour, and you are still working. Before, you lasted ${mmss(a.t)}.` : `${mmss(b.t)}. Last time you stopped at ${mmss(a.t)}. Your lungs are no longer the problem. Now it is your heart that is tiring: it has been pushing blood through a loaded body for ${Math.round(b.t / 60)} minutes. That was the second discovery. It is the next chapter.`);
  requestAnimationFrame(drawEnvelope);
}
function drawEnvelope() {
  const cv = $('#b-env'); if (!cv) return; const box = cv.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1); cv.width = box.width * dpr; cv.height = box.height * dpr;
  const c = cv.getContext('2d'), w = box.width, h = box.height; c.setTransform(dpr, 0, 0, dpr, 0, 0);
  const L = 44, B = 26, X = t => L + (w - L - 10) * Math.log(clamp(t, 10, 86400) / 10) / Math.log(8640), Y = g => 8 + (h - B - 8) * (1 - Math.log(g / 1.5) / Math.log(20 / 1.5));
  c.font = `11px ${css('--font') || 'system-ui'}`; c.textBaseline = 'middle';
  for (const [t, l] of [[10, '10 s'], [60, '1 min'], [600, '10 min'], [3600, '1 h'], [86400, '1 day']]) { c.strokeStyle = css('--line') || '#223040'; c.beginPath(); c.moveTo(X(t), 8); c.lineTo(X(t), h - B); c.stroke(); c.fillStyle = css('--muted'); c.textAlign = 'center'; c.fillText(l, X(t), h - 12); }
  for (const g of [2, 3, 6, 10, 20]) { c.strokeStyle = css('--line') || '#223040'; c.beginPath(); c.moveTo(L, Y(g)); c.lineTo(w - 10, Y(g)); c.stroke(); c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(g + ' G', L - 6, Y(g)); }
  const curve = (mods, color, width) => { const e = envelope(mods, 'couch'); c.strokeStyle = color; c.lineWidth = width; c.beginPath(); let on = false; for (const q of e) { if (q.g < 1.5 || q.g > 20) continue; const t = q.operate ?? 86400 * 60; if (t <= 0) continue; on ? c.lineTo(X(t), Y(q.g)) : c.moveTo(X(t), Y(q.g)); on = true; } c.stroke(); };
  curve([], css('--muted') || '#8A9BB0', 2); curve(['breath'], css('--accent') || '#8C83C5', 2.5);
  for (const [k, color] of [['natural', css('--muted')], ['breath', css('--accent')]]) { const q = ui.results[k]; if (!q) continue; c.fillStyle = color; c.beginPath(); c.arc(X(q.t), Y(RUN.g), 5, 0, 7); c.fill(); }
  c.textAlign = 'left'; c.fillStyle = css('--muted'); c.fillText('natural', X(14), Y(13)); c.fillStyle = css('--accent'); c.fillText('with the Breath Mod', X(700), Y(13)); c.fillStyle = css('--ink'); c.fillText('your two runs', X(ui.results.natural.t) + 8, Y(RUN.g) - 12);
}

// ---- stage plumbing ----
function show(view) {
  ui.view = view; $('#burn').dataset.view = view; if (controls) controls.enabled = view === 'anatomy';
  applyVision($('#b-gl'), $('#b-veil'), null, false);
}
function intro() {
  ui.run = null; ui.mods = []; setStage('intro'); show('station'); $('#b-compare').innerHTML = ''; $('#b-cards').innerHTML = '';
  say('You are on couch 4 of the burn deck. Bow is above you, the engine is far below your back, and the drive is at cruise. I want to see what a hard burn does to an unmodified body. I will hold the run when you reach a limit.', [['Begin the burn', () => startRun(false)]]);
}
function resize() {
  const cv = $('#b-gl'), box = $('#b-stage').getBoundingClientRect(); if (!renderer || !box.width) return;
  renderer.setPixelRatio(Math.min(box.width < 600 ? 1.5 : 1.75, devicePixelRatio || 1)); renderer.setSize(box.width, box.height, false);
  for (const S of [station, anatomy]) { S.camera.aspect = box.width / box.height; S.camera.fov = S === station ? (box.width < box.height ? 100 : 82) : (box.width < box.height ? 58 : 38); S.camera.updateProjectionMatrix(); }
  cv.style.width = '100%'; cv.style.height = '100%';
}
function frame(now) {
  ui.raf = requestAnimationFrame(frame);
  const dt = Math.min(0.1, (now - ui.last) / 1000 || 0); ui.last = now;
  if (ui.stage === 'burn1' || ui.stage === 'burn2') advance(dt);
  const R = ui.run, live = R && R.r, P = live ? perceive(R.r, R.s, R.p.body) : null, burning = ui.stage === 'burn1' || ui.stage === 'burn2';
  ui.phases = sound.update(burning ? P : null, burning && R ? clamp(R.gNow / RUN.g) : 0, dt);
  if (ui.view === 'station') { updateStation(station, R, P, dt); applyVision($('#b-gl'), $('#b-veil'), burning || ui.stage === 'limit' ? P : null, ui.vision); renderer.render(station.scene, station.camera); }
  else {
    const a = ui.anat; if (a.goal !== undefined && Math.abs(a.goal - a.load) > 0.01) { a.load += Math.sign(a.goal - a.load) * Math.min(Math.abs(a.goal - a.load), dt * 2.2); $('#a-load').value = a.load; } else a.goal = undefined;
    updateAnatomy(anatomy, dt); controls.update(); renderer.render(anatomy.scene, anatomy.camera);
  }
  drawInstruments(R, P);
  const fx = $('#b-fx'); if (fx) fx.innerHTML = P && burning ? P.active.map(e => `<li><b>${e.label}</b> <span class="cls ${e.cls}">${e.cls}</span><br><span>${e.why}</span></li>`).join('') : '';
  $('#b-clock').textContent = R ? `Simulated time ${mmss(R.s.t)} · clock ×${R.over ? 0 : R.speed}${R.speed > 1 && !R.over ? ' (sound stays in real time)' : ''}` : 'Simulated time 00:00 · clock ×1';
}
async function boot() {
  D = init(await (await fetch(DATA)).json()); K = D.const;
  try {
    [THREE, { OrbitControls }] = await Promise.all([import('three'), import('three/addons/controls/OrbitControls.js')]);
    renderer = new THREE.WebGLRenderer({ canvas: $('#b-gl'), antialias: true, powerPreference: 'high-performance' });
  } catch (e) { $('#burn').dataset.view = 'none'; $('#b-line').innerHTML = `This device could not start the 3D view. The same model, without the scene, is on the <a href="${ENG}">engineering page</a>.`; window.__burn = { ready: true, failed: String(e) }; return; }
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.15;
  station = buildStation(); anatomy = buildAnatomy(THREE, css('--accent') || '#8C83C5'); renderer.localClippingEnabled = true;
  controls = new OrbitControls(anatomy.camera, $('#b-gl')); controls.target.copy(anatomy.target); controls.enablePan = false; controls.minDistance = 0.35; controls.maxDistance = 2.2; controls.enableDamping = true; controls.enabled = false;
  const tog = (id, key, fn) => { const b = $(id); b.setAttribute('aria-pressed', String(ui[key])); b.onclick = () => { ui[key] = !ui[key]; if (fn) ui[key] = fn(ui[key]); b.setAttribute('aria-pressed', String(ui[key])); }; };
  tog('#t-sound', 'sound', on => sound.enable(on)); tog('#t-voice', 'voice', on => voice.enable(on)); tog('#t-vision', 'vision'); tog('#t-motion', 'motion');
  $('#a-load').oninput = e => { ui.anat.load = +e.target.value; ui.anat.goal = undefined; };
  $$('#a-layers input').forEach(i => { i.onchange = () => anatomy.show(i.value, i.checked); });
  $('#a-cut').oninput = e => { ui.anat.cut = +e.target.value; }; $('#a-explode').oninput = e => { ui.anat.explode = +e.target.value; };
  $$('#a-views button').forEach(b => { b.onclick = () => { anatomy.view(b.value, controls); const c = b.value === 'slice' ? 0.85 : 0; ui.anat.cut = c; $('#a-cut').value = c; }; });
  addEventListener('resize', resize); resize(); intro(); drawScreen(station, null);
  ui.last = performance.now(); ui.raf = requestAnimationFrame(frame);
  window.__burn = { ready: true, ui, skip, startRun, toAnatomy, toDiscovery, fit, RUN };
}
boot();
