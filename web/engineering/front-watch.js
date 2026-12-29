// Dust warning: from the first sign of a piece ahead to the repaired panel (engineering/protection/, issues 90 and 92).
// tools/story_front_watch.py writes watch.json (which answer is possible, from lab/studies/front-protection) and front.json with its binary (the
// part shapes and motions of the ship). This script only shows them. window.__watch is the hook for the browser checks.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';
import { createViewControls } from '../viewer/view-controls.js';

const $ = id => document.getElementById(id);
const root = $('watch'), stage = $('fw-stage'), canvas = $('fw-gl'), map = $('fw-map'), caption = $('fw-cap'), hud = $('fw-hud'), aid = $('fw-aid');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, touch = matchMedia('(pointer: coarse)').matches;
const STAGE_SECONDS = [4, 6, 6, 9, 9, 10];
const [QUIET, WARNING, DECISION, ACTION, IMPACT, AFTER] = STAGE_SECONDS.keys();
const TOTAL_S = STAGE_SECONDS.reduce((a, b) => a + b, 0);
const SLOW_FACTOR = 3;
const SCOUT_KM = 10000;
const CLOUD_ANGLE = Math.PI / 6;
const BREACH_M = 7;
const BREACH_RADIUS_M = 34;
const FRONT_SLOPE = Math.tan(Math.PI / 6);
const COLOUR = { shield: '#8b9299', frame: '#6d7782', layer: '#4b535c', plate: '#757d85', skin: '#2f7480', lance: '#aeb8c2', canister: '#59636e', tip: '#c89b4a', gun: '#56616c',
  mirror: '#dfe6ec', dark: '#0c0f13', eye: '#4d5a63', gold: '#d5bd85', copper: '#b06d38', hull: '#4a545f', mark: '#d9772f' };

let D, M, geo, three, parts, watch = { size: 'gram', speed: 'cruise', warning: '30000' };
const on = { eyes: true, guns: true, layers: true, field: true };
const ui = { t: 0, playing: false, slow: false, follow: true, part: null, state: null, dirty: true, last: 0, stopAt: null, rate: 1, named: null };

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ease = v => { const x = clamp(v); return x * x * (3 - 2 * x); };
const span = (v, a, b) => ease((v - a) / (b - a));
const whole = v => Math.round(v).toLocaleString('en-US');
const seconds = t => t >= 3600 ? `${whole(t / 3600)} hours` : t >= 90 ? `${whole(t / 60)} minutes` : t >= 10 ? `${whole(t)} s` : t >= 0.95 ? `${t.toFixed(1)} s` : `${t.toFixed(2)} s`;
const distance = km => km >= 1e6 ? `${whole(km / 1e6)} million km` : km >= 1 ? `${whole(+km.toPrecision(3))} km` : `${whole(km * 1e3)} m`;
const length = m => m >= 1 ? `${m.toFixed(0)} m` : m >= 0.01 ? `${whole(m * 100)} cm` : `${(m * 1e3).toFixed(m < 1e-3 ? 1 : 0)} mm`;
const energy = J => J >= 4.184e12 ? `${whole(J / 4.184e12)} kilotons of TNT` : J >= 4.184e9 ? `${whole(J / 4.184e9)} tons of TNT` : J >= 4.184e6 ? `${whole(J / 4.184e6)} kg of TNT` : J >= 4184 ? `${whole(J / 4184)} g of TNT` : `${(J / 4184).toFixed(1)} g of TNT`;

// ---------- the case the visitor chose --------------------------------------------------------------------------------------------
const isCloud = () => watch.size === 'cloud';
const row = () => D.cases[`${isCloud() ? 'grain' : watch.size}|${watch.speed}|${watch.warning === 'day' ? '300000' : watch.warning}`];
const speedKmS = () => D.speeds_km_s[watch.speed];

function situation() {
  const c = row(), day = watch.warning === 'day', size = D.sizes[isCloud() ? 'grain' : watch.size];
  const seenKm = !on.eyes ? 0 : day ? D.map_day.ahead_km[watch.speed] : isCloud() ? D.warnings_km[watch.warning] : c.seen ? D.warnings_km[watch.warning] : 0;
  const time = seenKm / speedKmS(), shot = on.guns && time > 0 && !day ? c.shot : null;
  const can = { route: isCloud() && day, vaporise: !isCloud() && !!shot && c.options.vaporise, sidestep: !isCloud() && time >= c.sidestep_s, close: time >= D.assumed.lids_shut_s };
  if (day && !isCloud()) Object.assign(can, { vaporise: false, sidestep: time > 0 });
  const answer = time === 0 ? 'none' : can.route ? 'route' : can.vaporise ? 'guns' : can.sidestep ? 'sidestep' : can.close ? 'brace' : 'late';
  const verdict = on.layers ? c.layer : c.bare;
  const lands = !['route', 'sidestep'].includes(answer);
  return { c, size, seenKm, time, shot, can, answer, verdict, lands, broken: lands && answer !== 'guns' && (verdict === 'through' || (verdict === 'open' && !on.layers)), hole: isCloud() ? D.hole[`grain|${watch.speed}`] : D.hole[`${watch.size}|${watch.speed}`],
    across: size.across_m, energy: c.energy_J };
}
const NAME = { grain: 'a small grain', milligram: 'a grain of 1 mg', gram: 'a piece of 1 g', kilogram: 'a rock of 1 kg', cloud: 'a region with more dust' };

function words(k, q) {
  const what = NAME[watch.size], What = what[0].toUpperCase() + what.slice(1), slower = whole(+(STAGE_SECONDS[IMPACT] * 0.55 / (M.layerGapM / (speedKmS() * 1e3))).toPrecision(1));
  if (k === QUIET) return on.eyes ? 'One telescope and the scouts watch the way ahead. The front layers are out. The gun doors are closed.' : 'Nobody looks ahead. The front layers are out all the same.';
  if (k === WARNING) {
    if (!q.time) return !on.eyes ? `No warning. ${What} is on its way, but nothing looks ahead.` : watch.size === 'grain' ? 'No warning. A grain this small cannot be seen.' : `No warning. ${What} was not seen.`;
    return watch.warning === 'day' ? `The dust map shows ${what} ${distance(q.seenKm)} ahead. That is one day away.` : `The sensors find ${what}, ${distance(q.seenKm)} ahead. It arrives in ${seconds(q.time)}.`;
  }
  if (k === DECISION) return { none: 'Nothing to decide. The front layers and the shield are always ready.', route: 'A day is enough to fly around it.',
    guns: `Small enough to turn into vapour, and there is time. The ship chooses the guns.`, sidestep: `${isCloud() || q.shot || !on.guns ? 'There is time to move' : 'Too heavy for the guns, but there is time to move'}. The ship steps aside.`,
    brace: isCloud() ? 'Too late to fly around it. The ship closes what is open.' : `${q.shot && !q.c.options.vaporise ? 'The guns could fire, but the vapour would not spread enough' : on.guns ? 'No answer ahead of the ship is fast enough' : 'The guns are off'}. The ship closes what is open.`,
    late: 'Too late for anything that moves. The shield must take it.' }[q.answer];
  if (k === ACTION) return { none: 'Nothing moves.', route: `A push of ${D.assumed.sidestep_m_s2} m/s² for a day moves the ship ${whole(D.map_day.sidestep_km)} km aside.`,
    guns: `${q.shot?.guns === 4 ? 'Four gun doors open, the heads come out' : 'All twelve gun doors open, the heads come out'} and fire at ${distance(q.shot?.fire_km || 0)}. The piece turns to vapour.`,
    sidestep: `The ship moves 45 m sideways, half its width. That takes ${seconds(q.c.sidestep_s)}.`, brace: 'The telescope shuts its lid, so no dust gets in. Work outside stops.', late: 'There is no time to close a lid.' }[q.answer];
  if (k === IMPACT) {
    if (q.answer === 'route') return 'The ship flies past. The region stays far to one side.';
    if (q.answer === 'sidestep') return `${What} passes beside the shield and misses.`;
    if (q.answer === 'guns') return `The vapour is now ${distance(2 * q.shot.spread_m / 1e3)} wide. Only a thin breath of gas reaches the front.`;
    if (isCloud()) return on.layers ? 'Many small grains burst on the front layer. The shield behind it takes thin gas.' : 'Without the front layers every grain hits the shield itself.';
    if (!on.layers) return `Without the front layers it hits the shield whole, with the energy of ${energy(q.energy)}.${q.broken ? ' It breaks through.' : ''}`;
    const start = `Slowed about ${slower} times: it bursts on the front layer with the energy of ${energy(q.energy)}. `;
    return start + (q.verdict === 'through' ? 'The burst spreads, but it is still too strong. It breaks through the shield.' : `The burst spreads over ${whole(M.layerGapM)} m. ${on.field ? 'The lance field turns some charged gas aside. ' : ''}The shield takes the rest.`);
  }
  if (!q.lands || q.answer === 'guns') return q.answer === 'guns' ? 'No hole in the sensor skin. The guns go back in and cool, and the doors close.' : 'No hit. The ship goes back to its course.';
  if (isCloud()) return on.layers ? 'The sensor skin lists every hit. Drones replace the worst panel first.' : 'The shield is pitted. It must be repaired from outside.';
  if (q.broken) return watch.size === 'kilogram' ? 'This would destroy the front of the ship. No part we know of stops a rock like this.' : 'The shield is open here. The ship needs a repair before it flies on, and may lose what stood behind the hole.';
  return `The sensor skin shows the place and size: a hole of ${length(q.hole)}. Drones take the panel out and bring a new one.`;
}

// ---------- shapes ------------------------------------------------------------------------------------------------------------------
function geometryOf(name) {
  if (geo.has(name)) return geo.get(name);
  const [first, count, start, size] = M.meshes[name], g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(M.positions.slice(first * 3, (first + count) * 3), 3));
  g.setIndex(new THREE.BufferAttribute(M.triangles.slice(start, start + size), 1));
  const out = toCreasedNormals(g, /^(shield|sheet)_/.test(name) ? 0.35 : 0.65); geo.set(name, out); return out;
}
const material = (colour, extra = {}) => new THREE.MeshStandardMaterial({ color: colour, roughness: 0.62, metalness: 0.35, side: THREE.DoubleSide, ...extra });
const make = (name, mat, parent, part) => { const o = new THREE.Mesh(geometryOf(name), mat); o.userData.part = part; parent.add(o); return o; };
const group = (parent, x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; };
function tube(parent, x0, x1, radius, mat, part) {
  const g = new THREE.CylinderGeometry(radius, radius, x1 - x0, 40, 1, true); g.rotateZ(Math.PI / 2);
  const o = new THREE.Mesh(g, mat); o.position.x = (x0 + x1) / 2; o.userData.part = part; parent.add(o); return o;
}
function flatSheet(loops, x, mat, parent, part) {
  const shape = new THREE.Shape(loops[0].map(p => new THREE.Vector2(...p)));
  shape.holes = loops.slice(1).map(l => new THREE.Path(l.map(p => new THREE.Vector2(...p))));
  const g = new THREE.ShapeGeometry(shape); g.applyMatrix4(new THREE.Matrix4().set(0, 0, 1, x, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1));
  const o = new THREE.Mesh(g, mat); o.userData.part = part; parent.add(o); return o;
}
const circle = (r, n = 96, y = 0, z = 0) => Array.from({ length: n }, (_, i) => [y + r * Math.cos(2 * Math.PI * i / n), z + r * Math.sin(2 * Math.PI * i / n)]);
function soft() {
  const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, '#fff'); g.addColorStop(0.35, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c);
}

function buildShip(scene) {
  const mats = Object.fromEntries(Object.entries({ shield: {}, frame: {}, layer: { roughness: 0.9, metalness: 0.05 }, plate: { roughness: 0.8, metalness: 0.1 }, skin: { roughness: 0.45, metalness: 0.4 }, lance: { roughness: 0.4, metalness: 0.7 }, canister: {},
    tip: { metalness: 0.7, roughness: 0.4 }, gun: {}, mirror: { metalness: 1, roughness: 0.12 }, dark: { roughness: 1, metalness: 0 }, eye: {}, gold: { metalness: 1, roughness: 0.15 }, copper: { metalness: 0.7 }, hull: {}, mark: { metalness: 0 } })
    .map(([k, extra]) => [k, material(COLOUR[k], extra)]));
  const ship = group(scene), s = M.shield, P = { ship, mats };
  make(s.skin, mats.shield, ship, 'shield'); make(s.rim, mats.frame, ship, 'shield'); make(s.truss, mats.frame, ship, 'shield');
  flatSheet([circle(s.nose.radius), ...M.lances.axes.map(a => circle(1.05, 32, ...a))], s.nose.x, mats.shield, ship, 'shield');
  tube(ship, s.neck[0], s.neck[1], s.neck[2], mats.hull, 'shield'); tube(ship, 60, s.neck[0], s.neck[2], mats.hull, null);
  flatSheet([circle(s.cover.r[1]), circle(s.cover.r[0]), ...s.cover.openings.map(([y, z, r]) => circle(r, 32, y, z).filter(p => Math.hypot(...p) > s.cover.r[0] + 0.05))], s.cover.x, mats.frame, ship, 'shield');

  P.layers = M.layers.map(q => {
    const g = group(ship); g.userData.travel = q.travel_m; const far = !!q.plates;
    make(q.sheet, mats.layer, g, 'layer'); flatSheet(q.flat.loops, q.flat.x, mats.layer, g, 'layer');
    const f = group(g, q.aft_x); make(q.rings, mats.frame, f, 'layer'); make(q.collars, mats.canister, f, 'layer');
    for (let k = 0; k < 12; k++) { const b = make(q.beam, mats.frame, f, 'layer'); b.rotation.x = Math.PI / 12 + k * Math.PI / 6; }
    if (far) {
      make(q.plates, mats.plate, g, 'layer'); make(q.rim, mats.frame, g, 'layer'); make(q.skin, mats.skin, g, 'skin');
      P.panel = group(g); make(q.panel, mats.plate.clone(), P.panel, 'layer'); make(q.panel_skin, mats.skin.clone(), P.panel, 'skin');
      P.fresh = P.panel.clone(); P.fresh.visible = false; g.add(P.fresh);
    }
    return g;
  });
  P.lanceStages = [];
  for (const [y, z] of M.lances.axes) {
    make(M.lances.canister, mats.canister, group(ship, 0, y, z), 'lance');
    M.lances.stages.forEach((q, k) => { const o = make(q.mesh, k % 2 ? mats.canister : mats.lance, group(ship, 0, y, z), 'lance'); o.userData.travel = q.travel_m; P.lanceStages.push(o); });
    const tip = make(M.lances.tip.mesh, mats.tip, group(ship, 0, y, z), 'lance'); tip.userData.travel = M.lances.tip.travel_m; P.lanceStages.push(tip);
  }
  P.guns = M.guns.azimuths.map(azimuth => {
    const bay = group(ship); bay.rotation.x = azimuth; const gun = { azimuth, doors: [], arms: [] }, r = M.guns.radius_m;
    for (const d of M.guns.doors) { const o = make(d.mesh, d.layer ? mats.plate : mats.shield, group(bay), 'gun'); o.userData.door = d; o.position.x = d.x; gun.doors.push(o); }
    for (const a of M.guns.arms) { const o = make(a.mesh, mats.lance, group(bay, a.x, r), 'gun'); o.userData.share = a.share; gun.arms.push(o); }
    gun.head = group(bay, M.guns.head_x, r); const back = group(gun.head, M.guns.carriage_x - M.guns.head_x); make(M.guns.carriage, mats.canister, back, 'gun');
    gun.shell = make(M.guns.head.shell, mats.gun.clone(), gun.head, 'gun'); gun.mirror = make(M.guns.head.mirror, mats.mirror.clone(), gun.head, 'gun'); make(M.guns.head.feed, mats.tip, gun.head, 'gun');
    const beam = new THREE.CylinderGeometry(M.guns.head_radius_m, M.guns.head_radius_m, 260, 28, 1, true); beam.rotateZ(Math.PI / 2); beam.translate(131, 0, 0);
    gun.beam = new THREE.Mesh(beam, new THREE.MeshBasicMaterial({ color: '#b79bff', transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide })); gun.head.add(gun.beam);
    return gun;
  });
  P.eyes = M.telescopes.azimuths.map(azimuth => telescope(ship, mats, azimuth));
  P.scout = scoutOf(scene, mats); P.scout.group.visible = false;
  P.drones = [0, 1].map(() => { const g = group(P.layers.at(-1)); const o = make(M.drone, mats.mark, g, null); o.scale.setScalar(2.2); g.visible = false; return g; });
  return P;
}
function telescope(ship, mats, azimuth) {
  const t = M.telescopes, bay = group(ship); bay.rotation.x = azimuth;
  tube(bay, t.pylon[0], t.pylon[1], t.pylon[2], mats.frame, 'eye').position.y = t.hinge_r;
  const swing = group(bay, t.hinge_x, t.hinge_r); const arm = new THREE.Mesh(new THREE.CylinderGeometry(t.arm_radius_m, t.arm_radius_m, t.arm_m - t.head_radius_m, 20), mats.frame);
  arm.position.y = -(t.arm_m - t.head_radius_m) / 2; arm.userData.part = 'eye'; swing.add(arm);
  const head = group(swing, 0, -t.arm_m); head.rotation.y = Math.PI;
  const look = { barrel: mats.eye, tube: mats.dark, mirror: mats.gold.clone(), second: mats.eye, cooling: mats.copper, bearing: mats.frame }, made = {};
  for (const [k, name] of Object.entries(t.parts)) made[k] = make(name, look[k], head, 'eye');
  const leaves = Array.from({ length: t.leaves }, (_, k) => { const turn = group(head); turn.rotation.x = 2 * Math.PI * k / t.leaves; const hinge = group(turn, t.leaf_x, t.leaf_r); make(t.leaf, mats.canister, hinge, 'eye'); return hinge; });
  made.barrel.material = mats.eye.clone(); const scar = new THREE.Mesh(new THREE.SphereGeometry(0.32, 16, 12), new THREE.MeshBasicMaterial({ color: '#000000' })); scar.scale.x = 1.7;
  scar.position.set(0.5, -t.head_radius_m * 0.72, t.head_radius_m * 0.62); head.add(scar);
  const beam = new THREE.CylinderGeometry(0.1, 0.1, 200, 8, 1, true); beam.rotateZ(Math.PI / 2); beam.translate(100 + t.half_m, -(t.aperture_m / 2 + 0.17), 0);
  const laser = new THREE.Mesh(beam, new THREE.MeshBasicMaterial({ color: '#59e7ef', transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); head.add(laser);
  return { swing, leaves, laser, scar, barrel: made.barrel, mirror: made.mirror };
}
function scoutOf(scene, mats) {
  const q = M.scouts, g = group(scene); make(q.bus, mats.eye, g, 'scout'); make(q.dish, mats.mirror, g, 'scout');
  const petals = Array.from({ length: q.petals }, (_, k) => { const turn = group(g); turn.rotation.x = 2 * Math.PI * k / q.petals; const hinge = group(turn, q.hinge_x, q.hinge_r); make(q.petal, mats.skin, hinge, 'scout'); return hinge; });
  return { group: g, petals };
}

function tornDisc(radius, x) {
  const edge = Array.from({ length: 28 }, (_, i) => { const a = 2 * Math.PI * i / 28, r = radius * (0.8 + 0.2 * Math.abs(Math.sin(i * 2.4))); return new THREE.Vector2(r * Math.cos(a), r * Math.sin(a)); });
  return new THREE.ShapeGeometry(new THREE.Shape(edge)).rotateY(Math.PI / 2).translate(x, 0, 0);
}

function buildEffects(scene, ship) {
  const dot = soft(), E = {}, hit = M.hit, far = M.layers.at(-1);
  E.hitX = hit.stowed_x + far.travel_m; E.gap = E.hitX - hit.shield_x;
  const glow = (colour, size) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: dot, color: colour, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); s.scale.setScalar(size); return s; };
  E.piece = glow('#ffffff', 5); scene.add(E.piece); E.vapour = glow('#c9b6ff', 1); scene.add(E.vapour); E.flash = glow('#fff1d0', 1); ship.add(E.flash);
  E.trail = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 60, 6).rotateZ(Math.PI / 2).translate(30, 0, 0), new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.6 })); scene.add(E.trail);
  const n = touch ? 1400 : 2600; E.seed = Float32Array.from({ length: n * 3 }, () => Math.random()); E.cloudPoints = new Float32Array(n * 3); E.cloudColours = new Float32Array(n * 3);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(E.cloudPoints, 3)); g.setAttribute('color', new THREE.BufferAttribute(E.cloudColours, 3));
  E.cloud = new THREE.Points(g, new THREE.PointsMaterial({ map: dot, size: 1.5, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); E.cloud.frustumCulled = false; ship.add(E.cloud);
  const disc = (radius, colour) => { const d = new THREE.Mesh(new THREE.CircleGeometry(radius, 48).rotateY(Math.PI / 2), new THREE.MeshBasicMaterial({ map: dot, color: colour, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide })); ship.add(d); return d; };
  E.warm = disc(E.gap * Math.tan(CLOUD_ANGLE), '#ff8a4c'); E.warm.position.set(hit.shield_x + 1.5, hit.y, hit.z); E.breath = disc(M.shield.radius_m, '#9f8cff'); E.breath.position.x = E.hitX + 1;
  E.hole = new THREE.Mesh(new THREE.CircleGeometry(1, 24).rotateY(Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#000000' })); E.hole.position.set(E.hitX + 0.25, hit.y, hit.z); ship.add(E.hole);
  E.ring = new THREE.Mesh(new THREE.RingGeometry(0.9, 1, 48).rotateY(Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#59e7ef', transparent: true, side: THREE.DoubleSide, depthWrite: false })); E.ring.position.set(E.hitX + 0.6, hit.y, hit.z); ship.add(E.ring);
  E.breach = new THREE.Group(); ship.add(E.breach);
  E.breach.add(new THREE.Mesh(tornDisc(BREACH_M, 0), new THREE.MeshBasicMaterial({ color: '#000000', side: THREE.DoubleSide })), new THREE.Mesh(tornDisc(BREACH_M * 1.35, -0.12), new THREE.MeshBasicMaterial({ color: '#ff6a3c', side: THREE.DoubleSide })));
  E.field = new THREE.Group(); ship.add(E.field);
  const base = M.shield.nose.x + 2, tip = E.hitX + 6;
  for (const [y, z] of M.lances.axes) for (let k = 0; k < 6; k++) {
    const a = k * Math.PI / 3, points = Array.from({ length: 25 }, (_, i) => { const u = Math.PI * i / 24, r = 9 * Math.sin(u); return new THREE.Vector3(base + (tip - base) * i / 24, y + r * Math.cos(a), z + r * Math.sin(a)); });
    const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), new THREE.LineDashedMaterial({ color: '#a394ff', dashSize: 1.6, gapSize: 1.2, transparent: true, opacity: 0 })); l.computeLineDistances(); E.field.add(l);
  }
  E.sparks = Array.from({ length: 70 }, () => { const s = glow('#ffe2b0', 9), a = Math.random() * 6.283, r = 6 + 36 * Math.sqrt(Math.random()); s.position.set(E.hitX - Math.max(0, r - M.shield.nose.radius) * Math.tan(Math.PI / 6) + 3, r * Math.cos(a), r * Math.sin(a)); s.userData.at = Math.random(); ship.add(s); return s; });
  const stars = new THREE.BufferGeometry().setFromPoints(Array.from({ length: 900 }, () => new THREE.Vector3().randomDirection().multiplyScalar(1500)));
  scene.add(new THREE.Points(stars, new THREE.PointsMaterial({ color: '#9fb0c4', size: 1.4, sizeAttenuation: false })));
  return E;
}

// ---------- poses: every picture is a function of the story time or of the chosen part state -----------------------------------------
function setGun(gun, { open = 0, out = 0, charge = 0, fire = 0, heat = 0 }) {
  for (const o of gun.doors) { const d = o.userData.door; o.visible = !d.layer || parts.layers[0].visible; o.position.x = d.x + d.travel_m * lanceOut - d.drop_m * Math.min(1, 4 * open); o.position.z = d.side * d.slide_m * Math.max(0, (4 * open - 1) / 3); }
  for (const a of gun.arms) a.position.x = M.guns.stroke_m * a.userData.share * out;
  gun.head.position.x = M.guns.head_x + M.guns.stroke_m * out;
  gun.mirror.material.emissive.set('#7f5cff'); gun.mirror.material.emissiveIntensity = charge * 1.3 + fire * 3;
  gun.shell.material.emissive.set('#ff5a1f'); gun.shell.material.emissiveIntensity = heat * 0.35; gun.beam.material.opacity = fire * 0.16; gun.beam.visible = fire > 0.01;
}
function setEye(eye, { out = 0, lid = 0, laser = 0, damaged = false }) {
  eye.swing.rotation.z = -Math.PI * out;
  eye.leaves.forEach((l, k) => { l.rotation.z = THREE.MathUtils.degToRad(M.telescopes.open_deg) * (damaged && k === 1 ? 0.15 * lid : lid); l.visible = !(damaged && k === 2); }); eye.scar.visible = damaged; eye.barrel.material.color.set(damaged ? '#241f1c' : COLOUR.eye);
  eye.laser.visible = laser > 0; eye.laser.material.opacity = 0.5 * laser; eye.mirror.material.color.set(damaged ? '#4a4030' : COLOUR.gold); eye.mirror.material.roughness = damaged ? 0.9 : 0.15;
}
let lanceOut = 1;
function setLances(out) { lanceOut = out; for (const l of parts.layers) l.position.x = l.userData.travel * out; for (const s of parts.lanceStages) s.position.x = s.userData.travel * out; }
function setScout(open) { for (const p of parts.scout.petals) p.rotation.z = -Math.PI / 2 * open; }
const FACING = [2, 3, 4, 5];

function stageAt(t) { let k = 0, left = t; while (k < AFTER && left >= STAGE_SECONDS[k]) left -= STAGE_SECONDS[k++]; return [k, clamp(left / STAGE_SECONDS[k])]; }
const stageStart = k => STAGE_SECONDS.slice(0, k).reduce((a, b) => a + b, 0);

function secondsLeft(k, u, q) {
  if (!q.time) return 0;
  if (k === ACTION && q.answer === 'guns') return u < 0.6 ? q.time * 0.94 + (q.shot.fire_km / speedKmS() - q.time * 0.94) * u / 0.6 : q.shot.fire_km / speedKmS() * (1 - (u - 0.6) / 0.4);
  const marks = { [WARNING]: [1, 0.97], [DECISION]: [0.97, 0.94], [ACTION]: [0.94, 0] }[k];
  return marks ? q.time * (marks[0] + (marks[1] - marks[0]) * u) : k === QUIET ? null : 0;
}

function poseStory() {
  const [k, u] = stageAt(ui.t), q = situation(), E = three.effects, hit = M.hit;
  for (const l of parts.layers) l.visible = on.layers;
  setLances(1);
  const guns = q.answer === 'guns', shut = q.time > 0 && q.can.close && !['route'].includes(q.answer);
  const open = guns ? (k === ACTION ? span(u, 0, 0.2) : k === IMPACT ? 1 : k === AFTER ? 1 - span(u, 0.55, 0.8) : 0) : 0;
  const out = guns ? (k === ACTION ? span(u, 0.15, 0.4) : k === IMPACT ? 1 : k === AFTER ? 1 - span(u, 0.25, 0.55) : 0) : 0;
  const charge = guns && k === ACTION ? span(u, 0.35, 0.6) * (1 - span(u, 0.72, 0.78)) : 0, fire = guns && k === ACTION ? span(u, 0.6, 0.63) * (1 - span(u, 0.7, 0.76)) : 0;
  const heat = guns ? (k === ACTION ? span(u, 0.65, 0.8) : k === IMPACT ? 1 : k === AFTER ? 1 - span(u, 0.1, 0.9) : 0) : 0;
  parts.guns.forEach((g, i) => setGun(g, guns && (q.shot.guns === 12 || FACING.includes(i)) ? { open, out, charge, fire, heat } : {}));
  const lid = on.eyes ? (k < ACTION ? 1 : k === ACTION ? (shut ? 1 - span(u, guns ? 0.5 : 0.1, guns ? 0.6 : 0.4) : 1) : k === IMPACT ? (shut ? 0 : 1) : shut ? span(u, 0.8, 1) : 1) : 0;
  const all = on.eyes && q.time >= D.assumed.turrets_out_s ? (k === QUIET ? 0 : k === WARNING ? span(u, 0.1, 0.8) : k === AFTER ? 1 - span(u, 0.6, 1) : 1) : 0;
  parts.eyes.forEach((eye, i) => setEye(eye, i ? { out: all, lid: all === 1 ? lid : 0, laser: all === 1 && k === DECISION ? 1 : 0 } : { out: 1, lid, laser: q.time && [WARNING, DECISION].includes(k) ? 1 : 0 }));

  const aside = q.answer === 'sidestep' ? (k < ACTION ? 0 : k === ACTION ? span(u, 0.1, 0.95) : k === IMPACT ? 1 : 1 - span(u, 0.4, 1)) : 0;
  parts.ship.position.y = -45 * aside;
  const slow = k === IMPACT ? u : 0, front = on.layers ? E.hitX : hit.shield_x, single = !isCloud();
  E.piece.visible = E.trail.visible = single && ((k >= WARNING && k < IMPACT && !(guns && k === ACTION && u > 0.66)) || (k === IMPACT && !guns && (q.answer === 'sidestep' || slow < 0.2)));
  const approach = k === IMPACT ? (q.answer === 'sidestep' ? front + 110 - 260 * u : front + 60 * (1 - slow / 0.2)) : front + 90 + 260 * (1 - clamp((ui.t - stageStart(WARNING)) / (stageStart(IMPACT) - stageStart(WARNING))));
  const dodged = q.answer === 'sidestep'; E.piece.scale.setScalar(dodged && k === IMPACT ? 9 : 5);
  E.piece.position.set(approach, dodged ? 3 : hit.y, dodged ? 0 : hit.z); E.trail.position.copy(E.piece.position); E.trail.material.opacity = q.time || k === IMPACT ? 0.5 : 0.12; E.piece.material.opacity = q.time || k === IMPACT ? 1 : 0.2;
  const boiling = guns && k === ACTION && u > 0.64 ? (u - 0.64) / 0.36 : guns && k === IMPACT ? 1 + u : 0;
  E.vapour.visible = boiling > 0; E.vapour.scale.setScalar(8 + 110 * boiling); E.vapour.material.opacity = 0.8 / (1 + 3 * boiling); E.vapour.position.set(front + 90 + 90 * (1 - clamp(boiling)), hit.y, hit.z);
  E.breath.material.opacity = guns && k === IMPACT ? 0.35 * Math.sin(Math.PI * u) : 0;

  const burst = single && q.lands && !guns && k === IMPACT ? clamp((slow - 0.2) / 0.55) : 0, after = clamp((slow - 0.75) / 0.25);
  E.flash.position.set(front + 0.5, hit.y, hit.z); E.flash.scale.setScalar(6 + 26 * Math.sqrt(burst)); E.flash.material.opacity = burst > 0 ? Math.max(0, 1 - burst * 1.6) : 0;
  poseCloud(burst, after); E.cloud.visible = burst > 0 && on.layers; E.cloud.material.opacity = 1 - after;
  E.warm.material.opacity = burst >= 0.85 ? (1 - 0.6 * after) * (q.verdict === 'through' ? 1 : 0.55) : 0; E.warm.material.color.set(q.verdict === 'through' ? '#ff4a30' : '#ff8a4c'); E.warm.scale.setScalar(on.layers ? 1 : 0.25);
  const fieldOn = on.field && on.layers && k === IMPACT && q.lands && !guns ? span(u, 0.1, 0.2) : 0; for (const l of E.field.children) l.material.opacity = 0.55 * fieldOn; E.field.visible = fieldOn > 0;
  for (const s of E.sparks) { const d = (u - s.userData.at) * 7; s.visible = isCloud() && k === IMPACT && q.lands; s.material.opacity = d > 0 && d < 1 ? 1 - d : 0; }

  const struck = on.layers && q.lands && !guns && !q.broken, repaired = k === AFTER ? u : 0, holeR = Math.max(0.25, q.hole / 2);
  E.hole.visible = on.layers && q.lands && !guns && ((k === IMPACT && burst > 0) || (k === AFTER && repaired < 0.35)); E.hole.scale.setScalar(holeR);
  poseBreach(E.breach);
  E.breach.visible = q.broken && (k === AFTER || (k === IMPACT && burst >= 0.85));
  E.ring.visible = k === AFTER && q.lands && !guns && on.layers; const beat = (repaired * 14) % 1; E.ring.scale.setScalar(1 + 5 * beat); E.ring.material.opacity = repaired < 0.45 ? 1 - beat : 0;
  poseRepair(struck ? repaired : 0);
  parts.scout.group.visible = false;
  ship3dCamera(k, u, q);
  paint(k, u, q);
}
// The hole goes through the near layer and the shield behind it, on the sloped front where the spread burst lands.
function poseBreach(breach) {
  const hit = M.hit, hitRadius = Math.hypot(hit.y, hit.z), y = hit.y / hitRadius, z = hit.z / hitRadius, near = M.layers[0];
  const surfaceX = hit.shield_x + (on.layers ? near.standoff_m + near.travel_m : 0) - (BREACH_RADIUS_M - hitRadius) * FRONT_SLOPE;
  const outward = new THREE.Vector3(1, y * FRONT_SLOPE, z * FRONT_SLOPE).normalize();
  breach.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), outward);
  breach.position.set(surfaceX, y * BREACH_RADIUS_M, z * BREACH_RADIUS_M).addScaledVector(outward, 0.6);
}
function poseCloud(progress, after) {
  const E = three.effects, hit = M.hit, reach = E.gap * progress, bend = on.field ? 1 : 0;
  for (let i = 0; i < E.cloudPoints.length; i += 3) {
    const a = E.seed[i] * 2 * Math.PI, r = Math.sqrt(E.seed[i + 1]), lag = 0.78 + 0.22 * E.seed[i + 2], charged = i % 9 < 3, p = clamp(progress * lag / 0.95), swept = charged ? bend * 22 * p * p : 0;
    const radius = r * Math.tan(CLOUD_ANGLE) * reach * lag + swept * (0.4 + r);
    E.cloudPoints[i] = E.hitX - reach * lag; E.cloudPoints[i + 1] = hit.y + radius * Math.cos(a); E.cloudPoints[i + 2] = hit.z + radius * Math.sin(a);
    const heat = 1 - 0.55 * p; E.cloudColours[i] = charged && bend ? 0.62 : heat; E.cloudColours[i + 1] = charged && bend ? 0.55 : 0.72 * heat; E.cloudColours[i + 2] = charged && bend ? 1 : 0.42 * heat;
  }
  E.cloud.geometry.attributes.position.needsUpdate = E.cloud.geometry.attributes.color.needsUpdate = true;
}
function poseRepair(u) {
  const gone = span(u, 0.35, 0.6), come = span(u, 0.6, 0.88), hit = M.hit, away = { x: 6, r: 30 }, n = Math.hypot(hit.y, hit.z), oy = hit.y / n, oz = hit.z / n;
  const place = (g, f) => g.position.set(away.x * Math.min(1, 2 * f), oy * away.r * Math.max(0, 2 * f - 1), oz * away.r * Math.max(0, 2 * f - 1));
  place(parts.panel, gone); parts.panel.visible = gone < 1; parts.fresh.visible = u > 0.6; place(parts.fresh, 1 - come);
  const lead = u < 0.35 ? { f: 1 - span(u, 0.12, 0.34) } : u < 0.6 ? { f: gone } : u < 0.88 ? { f: 1 - come } : { f: span(u, 0.9, 1) };
  parts.drones.forEach((d, i) => { d.visible = u > 0.1 && u < 0.995; place(d, lead.f); const side = i ? 1.4 : -1.4; d.position.x += hit.stowed_x + 0.35; d.position.y += hit.y - oz * side; d.position.z += hit.z + oy * side; d.rotation.set(Math.atan2(oz, oy), 0, -Math.PI / 2 + 0.5); });
}

// ---------- one part by itself ------------------------------------------------------------------------------------------------------
function posePart() {
  for (const e of [three.effects.piece, three.effects.trail, three.effects.vapour, three.effects.cloud, three.effects.hole, three.effects.breach, three.effects.ring, three.effects.field, ...three.effects.sparks]) e.visible = false;
  for (const e of ['flash', 'warm', 'breath']) three.effects[e].material.opacity = 0;
  parts.ship.position.y = 0; for (const l of parts.layers) l.visible = !(PART_ALONE[ui.part] || []).includes('layer'); poseRepair(0);
  const s = ui.state;
  setLances(ui.part === 'lance' && s === 'stowed' ? 0 : 1);
  parts.guns.forEach((g, i) => setGun(g, ui.part === 'gun' && i === 1 ? { closed: {}, open: { open: 1 }, out: { open: 1, out: 1 }, charging: { open: 1, out: 1, charge: 1 }, firing: { open: 1, out: 1, charge: 1, fire: 1 }, cooling: { open: 1, out: 1, heat: 1 } }[s] || {} : {}));
  parts.eyes.forEach((e, i) => setEye(e, ui.part === 'eye' && i === 0 ? { closed: { out: 1 }, watching: { out: 1, lid: 1 }, measuring: { out: 1, lid: 1, laser: 1 }, damaged: { out: 1, lid: 1, damaged: true } }[s] || {} : { out: i ? 0 : 1 }));
  parts.scout.group.visible = ui.part === 'scout'; parts.scout.group.position.set(330, 0, 90); setScout(s === 'flying' ? 1 : 0);
}
const PART_VIEW = {
  eye: () => { const t = M.telescopes, a = t.azimuths[0], r = t.hinge_r + t.arm_m; return [[t.hinge_x, r * Math.cos(a), r * Math.sin(a)], [11, -2.5, 6]]; },
  gun: () => { const a = M.guns.azimuths[1], r = M.guns.radius_m; return [[M.guns.head_x + M.guns.stroke_m * 0.8, r * Math.cos(a), r * Math.sin(a)], [9, -7, 9]]; },
  scout: () => [[330, 0, 90], [4.6, -2.6, 1.8]], layer: () => [[205, 0, 0], [62, -88, 34]], skin: () => [[M.hit.stowed_x + 41, M.hit.y, M.hit.z], [16, -9, 7]],
  lance: () => [[ui.state === 'stowed' ? 188 : 205, 0, 0], ui.state === 'stowed' ? [26, -46, 30] : [28, -92, 34]], shield: () => [[178, 0, 0], [66, -84, 40]],
};
const PART_ALONE = { lance: ['layer', 'skin'], shield: ['layer', 'skin', 'lance'] };

const toScene = ([x, y, z]) => new THREE.Vector3(x, z, -y);
function cameraTo(target, offset, snap = false) {
  three.goal = { target: toScene(target), position: toScene([target[0] + offset[0], target[1] + offset[1], target[2] + offset[2]]) };
  if (snap || calm) { three.camera.position.copy(three.goal.position); three.controls.target.copy(three.goal.target); three.controls.update(); three.goal = null; }
}
function ship3dCamera(k, u, q) {
  if (!ui.follow) return;
  const hit = M.hit, guns = q.answer === 'guns', side = [hit.shield_x + 22, 0, 0];
  const view = k === QUIET ? [[190, 0, 0], [95, -118, 42]] : k === WARNING ? [[176, 30, 33], [21, -25, 15]] : k === DECISION ? [[195, 0, 5], [110, -105, 40]]
    : k === ACTION ? (guns ? [[178, 0, 30], [44, -54, 34]] : q.answer === 'sidestep' ? [[200, -20, 0], [120, -60, 105]] : q.answer === 'brace' ? [[172, 30, 32], [24, -12, 16]] : [[195, 0, 5], [95, -105, 40]])
      : k === IMPACT ? (guns ? [[215, 0, 0], [120, -120, 40]] : q.answer === 'sidestep' ? [[200, -18, 0], [115, 130, 60]] : q.lands && !isCloud() ? [[side[0], hit.y, hit.z - 2], [18, -78, 22]] : [[205, -15, 0], [110, -115, 55]])
        : q.lands && !guns ? [[hit.stowed_x + 40, hit.y, hit.z], [24 + 6 * u, -20, 12]] : guns ? [[180, 0, 30], [46, -50, 36]] : [[190, 0, 0], [95, -118, 42]];
  const key = JSON.stringify([k, q.answer]);
  if (key !== three.viewKey) { three.viewKey = key; three.storyView = view; cameraTo(...view, k === IMPACT && ui.slow); }
}

// ---------- words, the way ahead -----------------------------------------------------------------------------------------------------
function paint(k, u, q) {
  const text = words(k, q); if (caption.textContent !== text) caption.textContent = text;
  document.querySelectorAll('.fw-steps button').forEach((b, i) => { const now = i === k; if ((b.getAttribute('aria-current') === 'step') !== now) now ? b.setAttribute('aria-current', 'step') : b.removeAttribute('aria-current'); });
  const left = secondsLeft(k, u, q);
  const open = q.lands && q.answer !== 'guns' && on.layers && !isCloud() && u < 0.9;
  const lines = k === AFTER ? [['Front layer', open ? 'one panel lost' : on.layers ? 'complete' : 'switched off'], ['Grains per leg', !on.layers ? D.counts_text.without_both_layers : open ? D.counts_text.one_panel_lost : D.counts_text.all_on]] : k === QUIET ? [['Speed', `${whole(speedKmS())} km/s`]] : [['What', NAME[watch.size]], ...(isCloud() ? [] : [['Width', length(q.across)]]), ['Distance', left > 0 ? distance(left * speedKmS()) : k < IMPACT ? 'not seen' : k === IMPACT ? 'here' : 'behind us'], ['Time left', left > 0 ? seconds(left) : k < IMPACT ? 'unknown' : '0 s']];
  const options = k === DECISION && q.time ? choices(q) : '';
  const html = lines.map(([a, b]) => `<div><span>${a}</span><b>${b}</b></div>`).join('') + options; if (hud.innerHTML !== html) hud.innerHTML = html;
  aid.hidden = !(parts.guns.some(g => g.beam.visible) || parts.eyes.some(e => e.laser.visible) || three.effects.field.visible);
  aid.textContent = three.effects.field.visible ? 'Dashed: the lance field, fiction, counts zero' : 'Beams are drawn as an aid. In space you would not see them.';
  drawMap(k, left, q);
}
function choices(q) {
  const list = isCloud() ? [['Fly around it', q.can.route, 'needs a day'], ['Close lids, stop work outside', q.can.close, `needs ${seconds(D.assumed.lids_shut_s)}`]]
    : [['Turn it to vapour', q.can.vaporise, !on.guns ? 'guns are off' : q.c.shot ? 'needs time to spread' : watch.size === 'kilogram' ? 'too heavy' : `needs more than ${seconds(D.assumed.guns_out_s)}`], ['Step aside', q.can.sidestep, `needs ${seconds(q.c.sidestep_s)}`],
      ...(q.c.push_m > 0 && on.guns ? [['Push it aside', false, `moves it ${length(q.c.push_m)}, needs 45 m`]] : []), ['Close the lids', q.can.close, `needs ${seconds(D.assumed.lids_shut_s)}`]];
  return `<ul>${list.map(([name, ok, why]) => `<li class="${ok ? 'ok' : 'no'}">${ok ? '✓' : '✕'} ${name}${ok ? '' : `<small>${why}</small>`}</li>`).join('')}</ul>`;
}
function drawMap(k, left, q) {
  const w = map.clientWidth, h = map.clientHeight, ratio = Math.min(devicePixelRatio || 1, 2); if (!w) return;
  if (map.width !== Math.round(w * ratio)) { map.width = Math.round(w * ratio); map.height = Math.round(h * ratio); }
  const c = map.getContext('2d'); c.setTransform(ratio, 0, 0, ratio, 0, 0); c.clearRect(0, 0, w, h); c.font = '12px ui-monospace, Menlo, monospace'; c.textBaseline = 'alphabetic';
  const x0 = 58, x1 = w - 20, top = watch.warning === 'day' ? 9 : 6, at = km => x0 + (x1 - x0) * clamp((Math.log10(Math.max(km, 100)) - 2) / (top - 2)), y = h * 0.52;
  c.strokeStyle = '#3a4a5e'; c.beginPath(); c.moveTo(x0, y); c.lineTo(x1, y); c.stroke();
  c.fillStyle = '#9aa9ba'; c.textAlign = 'center';
  for (let p = 2; p <= top; p += w < 520 || top > 6 ? 2 : 1) { const x = at(10 ** p); c.fillRect(x, y - 3, 1, 6); c.fillText(distance(10 ** p), clamp(x, 40, w - 46), y + 18); }
  const mark = (km, name, colour, line) => { const x = at(km); c.strokeStyle = colour; c.setLineDash([4, 3]); c.beginPath(); c.moveTo(x, y - 26 - 12 * line); c.lineTo(x, y); c.stroke(); c.setLineDash([]); c.fillStyle = colour; c.textAlign = x > w - 130 ? 'right' : 'left'; c.fillText(name, x + (x > w - 130 ? -4 : 4), y - 20 - 12 * line); };
  if (on.eyes) mark(SCOUT_KM, 'scouts', '#59e7ef', 0);
  if (on.guns && q.c.shot && !isCloud()) mark(q.c.shot.fire_km, 'guns fire', '#b79bff', 1);
  if (!isCloud()) mark(q.c.sidestep_s * speedKmS(), 'last moment to step aside', '#e7d36a', w < 520 ? 2 : 0);
  c.fillStyle = '#e8edf2'; c.beginPath(); c.moveTo(12, y - 9); c.lineTo(38, y - 9); c.lineTo(50, y); c.lineTo(38, y + 9); c.lineTo(12, y + 9); c.fill();
  if (left > 0) { c.fillStyle = '#ff7f73'; const x = at(left * speedKmS()); if (isCloud()) { c.globalAlpha = 0.5; c.fillRect(x, y - 12, 34, 24); c.globalAlpha = 1; } else { c.beginPath(); c.arc(x, y, 6, 0, 7); c.fill(); } }
}
function paintCounts() {
  const c = D.counts_text, now = on.layers ? c.all_on : c.without_both_layers;
  $('fw-count').innerHTML = `Harmful grains expected per leg, counted on the earlier flight plan: <b>${now}</b>${on.layers ? '' : ` instead of ${c.all_on}`}${!on.guns || !on.field || !on.eyes ? '. Guns, lance field and telescopes count zero, so the number stays.' : ''}`;
}

// ---------- loop and controls ----------------------------------------------------------------------------------------------------------
function resize() {
  const w = stage.clientWidth, h = stage.clientHeight; three.renderer.setPixelRatio(Math.min(devicePixelRatio || 1, touch ? 1.5 : 2)); three.renderer.setSize(w, h, false);
  three.camera.aspect = w / h; three.camera.fov = w / h < 1 ? 58 : 38; three.camera.updateProjectionMatrix(); ui.dirty = true;
}
function frame(now) {
  const dt = Math.min(0.1, (now - (ui.last || now)) / 1000); ui.last = now;
  if (ui.playing) {
    const [k] = stageAt(ui.t); ui.t = Math.min(TOTAL_S - 1e-6, ui.t + dt * ui.rate / (ui.slow && k === IMPACT ? SLOW_FACTOR : 1)); ui.dirty = true;
    if (ui.slow && k > IMPACT) { ui.slow = false; setPlaying(false); }
    if (ui.stopAt !== null && ui.t >= ui.stopAt) { ui.t = ui.stopAt; setPlaying(false); }
    if (ui.t >= TOTAL_S - 1e-5) setPlaying(false);
  }
  if (three.goal) {
    const f = 1 - Math.exp(-3.2 * dt); three.camera.position.lerp(three.goal.position, f); three.controls.target.lerp(three.goal.target, f); ui.dirty = true;
    if (three.camera.position.distanceTo(three.goal.position) < 0.05) three.goal = null;
  }
  if (three.controls.update()) ui.dirty = true;
  if (ui.dirty) { ui.dirty = false; ui.part ? posePart() : poseStory(); three.renderer.render(three.scene, three.camera); ui.named?.(namedParts()); }
  requestAnimationFrame(frame);
}
function setPlaying(yes) { ui.playing = yes; ui.last = 0; $('fw-play').textContent = yes ? '❚❚ Pause' : ui.t > TOTAL_S - 0.1 ? '↺ Again' : '▶ Play'; ui.dirty = true; }
function goTo(k, u = 0) { showPart(null); follow(); ui.t = stageStart(k) + u * STAGE_SECONDS[k]; three.viewKey = null; ui.dirty = true; }
function follow() { ui.follow = true; three.viewKey = null; $('fw-view').hidden = true; ui.dirty = true; }
function tell(next, [fromStage, fromShare], [toStage, toShare], rate) {
  Object.assign(watch, next); for (const s of document.querySelectorAll('[data-pick]')) s.value = watch[s.dataset.pick];
  for (const s of document.querySelectorAll('[data-switch]')) s.checked = on[s.dataset.switch] = true;
  paintCounts(); ui.slow = false; ui.rate = rate; ui.stopAt = stageStart(toStage) + toShare * STAGE_SECONDS[toStage];
  goTo(...(calm ? [toStage, toShare] : [fromStage, fromShare])); setPlaying(!calm);
}
function tellFreely() { ui.rate = 1; ui.stopAt = null; }
const NAMED_PARTS = [['Bow Shield', () => [M.shield.rim_x, -34, -28]], ['Front layer', () => [three.effects.hitX - 14, -24, 26]],
  ['Lances', () => [M.shield.nose.x + 14, 0, 0]], ['Dust gun', () => PART_VIEW.gun()[0]], ['Telescope', () => PART_VIEW.eye()[0]]];
function namedParts() {
  const w = stage.clientWidth, h = stage.clientHeight; three.camera.updateMatrixWorld();
  return ui.part ? [] : NAMED_PARTS.map(([name, at]) => { const p = parts.ship.localToWorld(new THREE.Vector3(...at())).project(three.camera); return { name, x: p.z < 1 ? (p.x + 1) / 2 * w : -1, y: (1 - p.y) / 2 * h }; });
}
function restart() { ui.slow = false; goTo(calm ? WARNING : QUIET); setPlaying(!calm); }

function showPart(key, state) {
  const changed = key !== ui.part; ui.part = key; const box = $('fw-part');
  document.querySelectorAll('button[data-part]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.part === key)));
  root.dataset.part = key || ''; box.hidden = !key; caption.hidden = hud.hidden = !!key; if (key) aid.hidden = true;
  parts.ship.traverse(o => { if (o.isMesh && o.userData.part) o.visible = !(PART_ALONE[key] || []).includes(o.userData.part); });
  if (key && state && !D.parts[key].states.some(([id]) => id === state)) state = undefined;
  if (!key) { ui.state = null; ui.dirty = true; return; }
  const p = D.parts[key]; ui.state = state || (p.states.length ? p.states[key === 'gun' ? 2 : p.states.length > 1 ? 1 : 0][0] : null); ui.playing = false; $('fw-play').textContent = '▶ Play';
  const states = p.states.map(([id, name]) => `<button type="button" data-state-of="${id}" aria-pressed="${id === ui.state}">${name}</button>`).join('');
  box.innerHTML = `<h3>${p.name} <small>${p.fiction ? 'fiction built on real science, counts zero' : 'counted in our numbers'}</small></h3><p>${p.text}</p>${states ? `<div class="fw-states" role="group" aria-label="State">${states}</div>` : ''}
    <dl><dt>Today</dt><dd>${p.lines.today}</dd><dt>The leap</dt><dd>${p.lines.leap}</dd><dt>What it costs</dt><dd>${p.lines.cost}</dd><dt>If it fails</dt><dd>${p.lines.failure}</dd></dl>`;
  box.querySelectorAll('[data-state-of]').forEach(b => b.addEventListener('click', () => { showPart(key, b.dataset.stateOf); $('fw-part').querySelector(`[data-state-of="${b.dataset.stateOf}"]`).focus(); }));
  if (changed || key === 'lance') cameraTo(...PART_VIEW[key](), false);
  if (key === 'gun' && ui.state === 'firing') { aid.hidden = false; aid.textContent = 'The beam is drawn as an aid. In space you would not see it.'; }
  ui.dirty = true;
}

async function start() {
  $('fw-start').disabled = true; $('fw-status').textContent = 'Loading…';
  [D, M] = await Promise.all(['watch.json', 'front.json'].map(async f => (await fetch(f)).json()));
  const blob = await (await fetch(M.file)).arrayBuffer(); M.positions = new Float32Array(blob, 0, M.points * 3); M.triangles = new Uint32Array(blob, M.points * 12); geo = new Map(); M.layerGapM = M.layers.at(-1).standoff_m + M.layers.at(-1).travel_m;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.setClearColor('#05070b');
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(38, 1, 0.3, 4000), frameOfShip = new THREE.Group(); frameOfShip.rotation.x = -Math.PI / 2; scene.add(frameOfShip);
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.35;
  const sun = new THREE.DirectionalLight('#fff4e2', 3.2); sun.position.set(260, 240, 220); const fill = new THREE.DirectionalLight('#7fa6d8', 0.7); fill.position.set(-160, -60, -200); scene.add(sun, fill);
  const controls = new OrbitControls(camera, canvas); controls.enableDamping = !calm; controls.minDistance = 2; controls.maxDistance = 420;
  three = { renderer, scene, camera, controls }; parts = buildShip(frameOfShip); three.effects = buildEffects(frameOfShip, parts.ship);
  const leave = () => { three.goal = null; if (!ui.part) { ui.follow = false; $('fw-view').hidden = false; } };
  const showWhole = () => { leave(); cameraTo([190, 0, 0], [95, -118, 42]); }, showClose = () => { leave(); const [target, offset] = three.storyView || [[190, 0, 0], [95, -118, 42]]; cameraTo(target, offset.map(v => v * 0.45)); };
  controls.addEventListener('start', leave); controls.addEventListener('change', () => { ui.dirty = true; });
  three.view = createViewControls({ THREE, camera, controls, canvas, bounds: () => new THREE.Box3(new THREE.Vector3(60, -60, -60), new THREE.Vector3(360, 100, 60)), whole: showWhole, letGo: () => canvas.blur(), wheelNeedsFocus: true, changed: () => { ui.dirty = true; } });
  new ResizeObserver(resize).observe(stage); resize(); cameraTo([190, 0, 0], [95, -118, 42], true);
  $('fw-gate').remove(); caption.hidden = hud.hidden = false; stage.classList.add('live'); root.classList.add('ready'); paintCounts(); restart(); requestAnimationFrame(frame);
  Object.assign(window.__watch, { ready: true, data: D, tell, tellFreely, showWhole, showClose, follow, turn: three.view.modeButtons, name: place => { ui.named = place; ui.dirty = true; }, inWords: { seconds, distance, energy }, situation, words: k => words(k, situation()), goTo: (k, u) => { setPlaying(false); goTo(k, u); if (three.goal) { camera.position.copy(three.goal.position); } ui.dirty = true; }, settle: () => { if (three.goal) { camera.position.copy(three.goal.position); controls.target.copy(three.goal.target); three.goal = null; } controls.update(); ui.dirty = true; },
    part: showPart, info: () => ({ triangles: renderer.info.render.triangles, calls: renderer.info.render.calls }), state: () => ({ stage: stageAt(ui.t)[0], playing: ui.playing, part: ui.part, state: ui.state, answer: situation().answer }) });
}

const needsStart = action => async () => { if (!window.__watch.ready) { if ($('fw-start').disabled) return; await begin(); } action(); };
async function begin() { try { await start(); } catch (e) { const s = $('fw-status'); if (s) s.textContent = `The 3D picture could not start: ${e.message}`; $('fw-start').disabled = false; throw e; } }
window.__watch = { ready: false, choose: (k, v) => { const s = document.querySelector(`[data-pick="${k}"]`); s.value = v; s.dispatchEvent(new Event('change')); }, begin };
$('fw-start').addEventListener('click', begin);
$('fw-play').addEventListener('click', needsStart(() => { if (ui.part) { showPart(null); follow(); } if (ui.t > TOTAL_S - 0.1) return restart(); setPlaying(!ui.playing); }));
$('fw-slow').addEventListener('click', needsStart(() => { goTo(IMPACT); ui.slow = true; setPlaying(true); }));
$('fw-view').addEventListener('click', follow);
document.querySelectorAll('[data-stage]').forEach(b => b.addEventListener('click', needsStart(() => { setPlaying(false); goTo(+b.dataset.stage, calm ? 0.9 : 0); if (!calm) setPlaying(true); })));
if (location.hash === '#sure') document.getElementById('sure').open = true;
const linked = location.hash.match(/^#part-([a-z]+)(?:-([a-z]+))?$/);
if (linked && document.querySelector(`[data-part="${linked[1]}"]`)) begin().then(() => { showPart(linked[1], linked[2]); root.scrollIntoView(); });
document.querySelectorAll('[data-pick]').forEach(s => s.addEventListener('change', () => { watch[s.dataset.pick] = s.value; if (window.__watch.ready) restart(); }));
document.querySelectorAll('[data-switch]').forEach(s => s.addEventListener('change', () => { on[s.dataset.switch] = s.checked; if (window.__watch.ready) { paintCounts(); if (ui.part) { showPart(null); follow(); } three.viewKey = null; ui.dirty = true; } }));
document.querySelectorAll('button[data-part]').forEach(b => b.addEventListener('click', needsStart(() => { if (ui.part === b.dataset.part) { showPart(null); follow(); } else showPart(b.dataset.part); })));
