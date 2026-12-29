// Engineering · Three ships (engineering/fortress/): WSI-1.1, Fortress-F and Fortress-S drawn from fortress.json (tools/story_fortress.py).
// Every shape comes from the study numbers; colours carry state (how close each system is to its limit at the chosen acceleration).
// Presentation only: the physics is the studies'. Blender frame (x bow, y, z dorsal) -> three (x, z, -y).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { createViewControls } from '../viewer/view-controls.js';
import { cyl, mat, rod, v3 } from './ship-shapes.js';
const $ = s => document.querySelector(s);
const DATA = 'fortress.json';
const G0 = 9.80665;
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const ui = { ship: 'wsi', g: 0.5, bigEngine: false, calm: matchMedia('(prefers-reduced-motion: reduce)').matches };
let D, renderer, scene, camera, controls, ship, parts = {}, ready = false;
window.__fortress = { ready: false };

// the slider: 0..100 -> 0.05..10 g on a log scale
const gOf = v => 0.05 * Math.pow(200, v / 100);
const vOf = g => 100 * Math.log(g / 0.05) / Math.log(200);

// ---- what an acceleration does to each ship (from the study values in fortress.json) ----
export function assess(id, g, bigEngine = false) {
  const S = D.ships[id], m = S.departure_t * 1e3, F = g * G0 * m, out = { g, thrust_MN: F / 1e6, notes: [] };
  out.structure = g / S.structure_g;                         // strength case
  out.sustained = g / S.sustained_structure_g;               // days-long case (fatigue, creep)
  if (id === 'wsi') {
    const Fmax = S.thrust_N;
    if (F <= Fmax * 1.0001) { out.drive = 'within the drive'; out.heat = F / Fmax; }
    else if (bigEngine) { out.drive = 'a bigger engine (same exhaust velocity)'; out.heat = F / Fmax; }
    else { out.drive = `beyond the drive: it gives ${(Fmax / (m * G0)).toFixed(2)} g`; out.heat = 1; out.impossible = true; }
    out.reaction = null;
  } else if (id === 'fortress_f') {
    const P = S.jet_W, Fcap = 2 * P / S.ve;
    if (F <= Fcap) { out.drive = 'cruise at the design power'; out.heat = F / Fcap; out.reaction = null; }
    else {
      // FD-S1: constant jet power, more reaction mass. The flow is scaled so 10 g gives FDA's 131 t a minute (their nozzle efficiency).
      const ve = 2 * P / F, k = S.surge.emergency_t_per_min * 1e3 / 60 / ((10 * G0 * m) ** 2 / (2 * P)), flow = k * F / ve;
      out.drive = `surge: exhaust velocity ${(ve / 1e3).toFixed(0)} km/s`; out.heat = 1;
      out.reaction = { t_per_min: flow * 60 / 1e3, reserve_min: g > S.sustained_structure_g ? S.surge.reserve_t * 1e3 / flow / 60 : null };
    }
  } else {
    out.drive = g <= S.design_g ? 'held at the required power' : 'beyond even the requirement'; out.heat = g / S.design_g; out.reaction = null;
  }
  return out;
}

const level = u => (u <= 0.8 ? 'ok' : u <= 1.0 ? 'near' : 'over');
const COL = { ok: 0x3fae6a, near: 0xe0a83a, over: 0xe0523f, neutral: 0x8a8f99, new: 0x5aa9ff, req: 0xd36bd0 };

// ---- geometry, all from fortress.json ----
function build() {
  const G = D.geometry, root = new THREE.Group();
  const aft = G.x_aft, deck = G.farm_x[0];
  // body and core casing
  parts.body = cyl(G.body_r, aft, deck, mat(COL.neutral, 0.18)); root.add(parts.body);
  // WSI rails: six paired rails at the rail radius (the main beam), then the three outer beams along the blade edges
  parts.rails = new THREE.Group(); parts.railMat = mat(COL.ok);
  for (let k = 0; k < 6; k++) { const a = k * Math.PI / 3 + Math.PI / 6; parts.rails.add(rod([aft, G.rail_r * Math.cos(a), G.rail_r * Math.sin(a)], [deck, G.rail_r * Math.cos(a), G.rail_r * Math.sin(a)], 0.35, parts.railMat)); }
  for (const deg of G.beam_az_deg) { const a = deg * Math.PI / 180, y = G.beam_r * Math.cos(a), z = G.beam_r * Math.sin(a); parts.rails.add(rod([aft, y, z], [G.brow_x[0], y, z], 0.8, parts.railMat)); }
  root.add(parts.rails);
  // radiator blades by zone
  parts.bladeMats = {}; parts.blades = new THREE.Group();
  for (const z of G.zones) {
    const m = mat(COL.ok, 0.9); parts.bladeMats[z.id] = m;
    for (const az of G.blades) {
      const a = az * Math.PI / 180, w = G.r_outer - G.r_root, sh = new THREE.Mesh(new THREE.BoxGeometry(z.x[1] - z.x[0], w, 0.4), m);
      const c = (G.r_root + G.r_outer) / 2; sh.position.copy(v3((z.x[0] + z.x[1]) / 2, c * Math.cos(a), c * Math.sin(a)));
      sh.rotation.x = -a; parts.blades.add(sh);
    }
  }
  root.add(parts.blades);
  // the requirement for Fortress-S: the radiating area it would need, as a ghost blade extension
  parts.reqBlades = new THREE.Group(); const reqMat = mat(COL.req, 0.28);
  // rings (two, locked for a burn)
  parts.rings = new THREE.Group(); const ringMat = mat(COL.neutral, 0.75);
  for (const x of [G.ring_x[0] + 3, G.ring_x[1] - 3]) { const t = new THREE.Mesh(new THREE.TorusGeometry(G.ring_r, 1.6, 8, 64), ringMat); t.rotation.y = Math.PI / 2; t.position.copy(v3(x, 0, 0)); parts.rings.add(t); }
  root.add(parts.rings);
  // farm vessels
  parts.tankMat = mat(0x7fa8d8, 0.85); parts.tanks = new THREE.Group();
  for (const v of G.vessels) { const a = v.az * Math.PI / 180; parts.tanks.add(cyl(v.a, v.x[0], v.x[1], parts.tankMat, v.R * Math.cos(a), v.R * Math.sin(a), 20)); }
  root.add(parts.tanks);
  // Bow Shield (Brow)
  const brow = cyl(G.brow_r, G.brow_x[0], G.brow_x[1], mat(COL.neutral, 0.5), 0, 0, 48); root.add(brow);
  // drive: four nozzles aft
  parts.driveMat = mat(0xd2553c); parts.drive = new THREE.Group();
  for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2 + Math.PI / 4, n = new THREE.Mesh(new THREE.ConeGeometry(3.2, 12, 20, 1, true), parts.driveMat);
    n.rotation.z = Math.PI / 2; n.position.copy(v3(aft - 6, 6 * Math.cos(a), 6 * Math.sin(a))); parts.drive.add(n); }
  root.add(parts.drive);
  // Fortress-F additions: braced core (struts, battens, stays, nodes), tank compartments, burn stays
  const C = D.ships.fortress_f.core; parts.ff = new THREE.Group(); parts.coreMat = mat(COL.new); const stayMat = mat(COL.new, 0.6);
  const rc = 3.6, n = C.struts, bay = (deck - aft) / C.bays;
  for (let k = 0; k < n; k++) { const a = 2 * Math.PI * k / n; parts.ff.add(rod([aft, rc * Math.cos(a), rc * Math.sin(a)], [deck, rc * Math.cos(a), rc * Math.sin(a)], C.strut_r, parts.coreMat)); }
  const nodeGeo = new THREE.SphereGeometry(0.9, 8, 6);
  for (let b = 0; b <= C.bays; b++) {
    const x = aft + b * bay;
    for (let k = 0; k < n; k++) {
      const a = 2 * Math.PI * k / n, a2 = 2 * Math.PI * (k + 1) / n;
      parts.ff.add(rod([x, rc * Math.cos(a), rc * Math.sin(a)], [x, rc * Math.cos(a2), rc * Math.sin(a2)], 0.18, parts.coreMat));       // batten
      parts.ff.add(rod([x, rc * Math.cos(a), rc * Math.sin(a)], [x, G.rail_r * Math.cos(a + Math.PI / 6), G.rail_r * Math.sin(a + Math.PI / 6)], 0.12, stayMat)); // tie to rails
      if (b < C.bays) parts.ff.add(rod([x, rc * Math.cos(a), rc * Math.sin(a)], [x + bay, rc * Math.cos(a2), rc * Math.sin(a2)], 0.08, stayMat));            // diagonal stay
      const nd = new THREE.Mesh(nodeGeo, parts.coreMat); nd.position.copy(v3(x, rc * Math.cos(a), rc * Math.sin(a))); parts.ff.add(nd);
    }
  }
  for (const v of G.vessels) { const a = v.az * Math.PI / 180, h = (v.x[1] - v.x[0]) / C.compartments;
    for (let i = 1; i < C.compartments; i++) { const r = new THREE.Mesh(new THREE.TorusGeometry(v.a + 0.15, 0.35, 6, 24), parts.coreMat); r.rotation.y = Math.PI / 2;
      r.position.copy(v3(v.x[0] + i * h, v.R * Math.cos(a), v.R * Math.sin(a))); parts.ff.add(r); } }
  for (const x of [G.ring_x[0] + 3, G.ring_x[1] - 3]) for (let k = 0; k < 6; k++) { const a = k * Math.PI / 3;
    parts.ff.add(rod([x - G.ring_r * 0.7, rc * Math.cos(a), rc * Math.sin(a)], [x, G.ring_r * Math.cos(a), G.ring_r * Math.sin(a)], 0.14, stayMat)); }
  root.add(parts.ff);
  // Fortress-S requirement: blades that would be needed (area factor), as ghost extensions beyond the radiator envelope
  const fac = D.ships.fortress_s.blade_area_factor, hot = G.zones[0];
  for (const az of G.blades) { const a = az * Math.PI / 180, w0 = G.r_outer - G.r_root, w = w0 * (fac - 1), c = G.r_outer + w / 2;
    const sh = new THREE.Mesh(new THREE.BoxGeometry(hot.x[1] - hot.x[0], w, 0.4), reqMat); sh.position.copy(v3((hot.x[0] + hot.x[1]) / 2, c * Math.cos(a), c * Math.sin(a))); sh.rotation.x = -a; parts.reqBlades.add(sh); }
  root.add(parts.reqBlades);
  parts.reqDrive = new THREE.Group(); const pf = Math.sqrt(D.ships.fortress_s.power_factor);
  for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2 + Math.PI / 4, nz = new THREE.Mesh(new THREE.ConeGeometry(3.2 * pf, 12 * pf, 20, 1, true), reqMat);
    nz.rotation.z = Math.PI / 2; nz.position.copy(v3(aft - 6 * pf, 6 * pf * Math.cos(a), 6 * pf * Math.sin(a))); parts.reqDrive.add(nz); }
  root.add(parts.reqDrive);
  scene.add(root);
  ship = root;
}

function setColours() {
  const id = ui.ship, A = assess(id, ui.g, ui.bigEngine);
  parts.ff.visible = id !== 'wsi'; parts.reqBlades.visible = id === 'fortress_s'; parts.reqDrive.visible = id === 'fortress_s';
  // the load path that carries the thrust: WSI's rails alone, or the braced core with the rails as battens
  const s = A.structure;
  parts.railMat.color.setHex(COL[level(id === 'wsi' ? s : Math.max(s, 0))]);
  parts.coreMat.color.setHex(id === 'wsi' ? COL.new : COL[level(Math.max(s, A.sustained > 1 ? 0.9 : 0))]);
  for (const [z, m] of Object.entries(parts.bladeMats)) m.color.setHex(z === 'HOT' ? COL[level(A.heat)] : COL.ok);
  const rm = A.reaction && A.reaction.reserve_min;
  parts.tankMat.color.setHex(rm == null ? 0x7fa8d8 : rm < 5 ? COL.over : COL.near);
  parts.driveMat.color.setHex(A.impossible ? COL.over : 0xd2553c);
  side(A);
}

const pct = u => `${Math.round(100 * u)} %`;
function side(A) {
  const S = D.ships[ui.ship], cw = D.crew_week;
  const row = (k, v, u) => `<tr><th>${k}</th><td class="${u === undefined ? '' : 'st-' + level(u)}">${v}</td></tr>`;
  let t = `<h3>${S.name} <span class="cls ${S.class}">${S.class}</span></h3><p class="meta">${S.role} · ${Math.round(S.departure_t).toLocaleString('en')} t at departure</p><table>`;
  t += row('Thrust needed', `${A.thrust_MN.toFixed(0)} MN`) + row('Drive', A.drive, A.impossible ? 2 : undefined);
  t += row('Structure (strength)', pct(A.structure), A.structure) + row('Structure (days at this load)', pct(A.sustained), A.sustained);
  t += row('Drive heat against the radiators', pct(A.heat), A.heat);
  if (A.reaction) { const r = A.reaction;
    t += r.reserve_min == null ? row('Reaction mass', `${r.t_per_min.toFixed(1)} t a minute, from the mission propellant`)
      : row('Reaction mass', `${r.t_per_min.toFixed(0)} t a minute; the ${Math.round(D.ships.fortress_f.surge.reserve_t)} t surge reserve lasts ${r.reserve_min < 120 ? r.reserve_min.toFixed(1) + ' min' : (r.reserve_min / 60).toFixed(1) + ' h'}`, r.reserve_min < 5 ? 2 : 0.9); }
  t += '</table>';
  const nat = ui.g <= cw.natural.sustainable ? 'a natural crew can keep working for a week' : ui.g <= cw.stack.sustainable ? 'for days only with the Burn Stack' : 'beyond a week for any crew; minutes or hours only, lying down';
  t += `<p><b>Crew at ${ui.g.toFixed(2)} g:</b> ${nat}.</p>`;
  if (ui.ship === 'wsi' && ui.bigEngine && A.structure > 1) t += `<p class="st-over"><b>A bigger engine alone breaks the ship:</b> the main beam and the three outer beams carry ${D.ships.wsi.structure_g.toFixed(2)} g; this load is ${A.structure.toFixed(1)} times that, and the radiators must reject ${A.heat.toFixed(1)} times their design heat.</p>`;
  if (ui.ship === 'fortress_s') t += `<p class="meta">${S.verdict}</p>`;
  $('#fx-side').innerHTML = t;
}

// frame the whole ship: its bounding sphere inside the narrower field of view, from the current viewing direction
function fit() {
  const G = D.geometry, R = 0.5 * (G.farm_x[1] - G.x_aft + 20) * 1.08, vf = camera.fov * Math.PI / 180, hf = 2 * Math.atan(Math.tan(vf / 2) * camera.aspect);
  const d = R / Math.sin(Math.min(vf, hf) / 2), dir = camera.position.clone().sub(controls.target).normalize();
  camera.position.copy(controls.target).addScaledVector(dir, d);
}
const CLOSE_LOOK = 0.5;
let nameParts = null;
function placeNames(width, height) {
  const G = D.geometry, hot = G.zones[0];
  const at = [['Radiators', (hot.x[0] + hot.x[1]) / 2, 0, G.r_outer * 0.7], ['Engines', G.x_aft - 10, 0, 0], ['Long beams', (G.farm_x[0] + G.farm_x[1]) / 2, 0, G.beam_r], ['Tanks', G.farm_x[1], 0, 0]];
  nameParts(at.map(([name, ...place]) => { const p = v3(...place).project(camera); return { name, x: (p.x + 1) / 2 * width, y: (1 - p.y) / 2 * height }; }));
}
const FIRST_LOOK_FROM = [330, 260, 420];
function wholeShip() {
  controls.target.set((D.geometry.x_aft + D.geometry.farm_x[1]) / 2, 0, 0);
  camera.position.set(...FIRST_LOOK_FROM);
  fit();
  controls.update();
}
function shareTheControls(canvas) {
  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = !ui.calm;
  controls.minDistance = 40;
  controls.maxDistance = 1600;
  const shipBounds = new THREE.Box3().setFromObject(ship);
  const view = createViewControls({ THREE, camera, controls, canvas, bounds: () => shipBounds, whole: wholeShip, meshes: () => [ship] });
  wholeShip();
  return { whole: wholeShip, drag: view.modeButtons, close: () => { wholeShip(); camera.position.sub(controls.target).multiplyScalar(CLOSE_LOOK).add(controls.target); controls.update(); },
    named: place => { nameParts = place; } };
}
function frame() {
  const box = $('#fx-stage').getBoundingClientRect();
  if (renderer && box.width > 0) {
    const w = Math.round(box.width), h = Math.round(box.height);
    if (renderer.domElement.width !== Math.round(w * renderer.getPixelRatio())) { renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); fit(); }
    controls.update(); renderer.render(scene, camera);
    if (nameParts) placeNames(w, h);
  }
  requestAnimationFrame(frame);
}

async function boot() {
  D = await (await fetch(DATA)).json();
  const canvas = $('#fx-view');
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 1.75));
  } catch (e) { $('#fx-tag').textContent = 'This browser cannot draw the 3D view; the panel still answers.'; }
  scene = new THREE.Scene(); scene.background = new THREE.Color(0x070a0f);
  camera = new THREE.PerspectiveCamera(32, 1.6, 1, 5000); camera.position.set(...FIRST_LOOK_FROM);
  scene.add(new THREE.HemisphereLight(0xdfe8ff, 0x20242c, 1.1)); const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(200, 400, 300); scene.add(sun);
  build();
  const look = renderer && shareTheControls(canvas);
  for (const b of document.querySelectorAll('.fx-ships button')) b.addEventListener('click', () => {
    ui.ship = b.dataset.ship; for (const x of document.querySelectorAll('.fx-ships button')) x.setAttribute('aria-selected', String(x === b));
    $('#fx-engine').closest('label').hidden = ui.ship !== 'wsi'; setColours(); });
  const gi = $('#fx-g'); gi.value = vOf(ui.g);
  gi.addEventListener('input', () => { ui.g = gOf(+gi.value); $('#fx-g-out').textContent = `${ui.g < 1 ? ui.g.toFixed(2) : ui.g.toFixed(1)} g`; setColours(); });
  gi.dispatchEvent(new Event('input'));
  $('#fx-engine').addEventListener('change', e => { ui.bigEngine = e.target.checked; setColours(); });
  if (renderer) { $('#fx-stage').classList.add('live'); requestAnimationFrame(frame); }
  ready = true;
  window.__fortress = { ready, look, data: D, assess, ui, set: (ship, g, big = false) => { document.querySelector(`.fx-ships button[data-ship="${ship}"]`).click(); ui.bigEngine = big; $('#fx-engine').checked = big; gi.value = vOf(g); gi.dispatchEvent(new Event('input')); ui.g = g; $('#fx-g-out').textContent = `${g < 1 ? g.toFixed(2) : g.toFixed(1)} g`; setColours(); return assess(ship, g, big); }, data: D };
}
boot();
