// Luna Yard · the working factory (#179, program #172): the six yard modules around the shared ship on one normalized progress.
//
// createYardScene(THREE, { ship, idOf, component, port, createFigure }) -> scene
//   ship          the host's ship, unscaled, in the space the scene's group is added to; shown at the yard only and handed back by dispose()
//   idOf(object)  component id of an object of the ship; component = the id of the part the visitor follows
//   port          component id of the ship's own docking port, the last stop
//   createFigure  optional (slot) => Object3D standing at its origin, +Y up, facing -Z; replaces the simple stand-in workers
//   parts         optional { bounds, brow, followed, port: { position, outward } } for a host without component ids
// scene.seek(progress, { scenario, aspect, reducedMotion, insets }) -> state      a pure function of its arguments: play, pause, rewind
// scene.advance(progress, seconds, scenario) -> progress                          the host's clock, at the pace of each chapter
// scene.changeScenario(progress, from, to) -> progress                            the same moment on another inspection path
// scene.stops, scene.durationOf(scenario), scene.apply(camera), scene.trim(camera, viewportHeight), scene.light, scene.dispose()
// The host owns renderer, camera, clock and captions; `state.caption` is what to show and `state.veil` how dark a cut is.
//
// Metres in the ship's runtime axes, bow +X, up +Y. Layout, sizes and timing are staged; canon gives none (ISM-29 to ISM-37).
import { createYardFrame } from './yard-frame.js';
import { createFreight, freightPlan } from './yard-freight.js';
import { createYardFabrication } from './yard-fabrication.js';
import { createYardHandling, YARD_HANDLING_PHASES } from './yard-handling.js';
import { createYardInspection, inspectionAt, phaseStops, SCENARIOS, stationLayout } from './yard-inspection.js';
import { createYardVisit } from './yard-visit.js';

export { SCENARIOS };
export const LOT = 'LY-179 · Brow panel fixtures';

const INSPECTION_SECONDS = { pass: 42, repair: 95, hold: 46, unchecked: 20 };
const CHAPTERS = [
  { stop: 'surface', travel: 0, hold: 18 },
  { stop: 'lift', travel: 0, hold: 12 },
  { stop: 'terminal', travel: 0, hold: 22 },
  { stop: 'harbor', travel: 0, hold: 26 },
  { stop: 'departure', travel: 4, hold: 9 },
  { stop: 'approach', travel: 0, hold: 14 },
  { stop: 'reveal', travel: 7, hold: 10 },
  { stop: 'berth', travel: 7, hold: 12 },
  { stop: 'fabrication', travel: 9, hold: 44 },
  { stop: 'handling', travel: 6, hold: 24 },
  { stop: 'inspection', travel: 14, hold: INSPECTION_SECONDS.pass },
  { stop: 'installation', travel: 10, hold: 52 },
  { stop: 'airlock', travel: 10, hold: 12 },
];
const VEIL_SECONDS = 0.8;
const VISIT_VEIL_SHARE = 0.18;
const FREIGHT_LEG = { surface: [0, 0.24], terminal: [0.24, 0.48], harbor: [0.48, 0.76], yard: [0.76, 1] };
const CLIMB_FROM = 0.7;
const TERMINAL_CAPTION = { title: 'The transfer terminal', basis: 'CANON',
  text: 'The tether ends here. An arm moves the lot from the climber to a freighter, and never lets go before the freighter’s clamps have closed.' };
const HELD_CAPTIONS = {
  hold: { title: 'The bay stays empty', text: 'The set is in quarantine, so nothing is fitted here. Repair it and scan it again, or look around the ship first.', basis: 'STAGED' },
  unchecked: { title: 'The bay stays empty', text: 'The set was never scanned, so it was stopped at the gate and nothing is fitted here.', basis: 'STAGED' },
};

const TRAY = { size: [2.4, 0.08, 1.6], columns: 6, rows: 3, pitch: [0.385, 0.5] };
const ROW_LENGTH = 6;
const SETTER_CLEAR_OF_SKIN_M = 1.42;
const CLEAR_VIEW_OF_PORT = { up_rad: 0.143, aft_rad: 0.31 };
const FRAME_FIGURE_BODY_M = 1.478;
const COLORS = { followed: 0xe9b85a, structure: 0x98a3ae, deck: 0x5d6874, service: 0xd8a23c, hull: 0xd5dae0, dark: 0x262d36, lamp: 0xffe2b0 };

const clamp01 = v => Math.min(1, Math.max(0, v));
const smooth = k => k * k * (3 - 2 * k);
const mix = (a, b, k) => a + (b - a) * k;
const mix3 = (a, b, k) => a.map((v, i) => mix(v, b[i], k));
const part = (k, from, to) => clamp01((k - from) / (to - from));
const box = (x0, x1, y0, y1, z0, z1) => ({ min: [x0, y0, z0], max: [x1, y1, z1] });

const nominalSeconds = CHAPTERS.reduce((sum, c) => sum + c.travel + c.hold, 0);
const chapters = CHAPTERS.map((chapter, index) => {
  const before = CHAPTERS.slice(0, index).reduce((sum, c) => sum + c.travel + c.hold, 0);
  return { ...chapter, index, from: before / nominalSeconds, start: (before + chapter.travel) / nominalSeconds, to: (before + chapter.travel + chapter.hold) / nominalSeconds };
});
const chapterOf = Object.fromEntries(chapters.map(c => [c.stop, c]));
const holdSeconds = (chapter, scenario) => chapter.stop === 'inspection' ? INSPECTION_SECONDS[scenario] : chapter.hold;
const segments = scenario => chapters.flatMap(c => [
  { from: c.from, to: c.start, seconds: c.travel }, { from: c.start, to: c.to, seconds: holdSeconds(c, scenario) },
]).filter(s => s.seconds > 0);

export const durationOf = (scenario = 'pass') => segments(scenario).reduce((sum, s) => sum + s.seconds, 0);

export function advance(progress, seconds, scenario = 'pass') {
  let at = clamp01(progress), left = seconds;
  for (const s of segments(scenario)) {
    if (at >= s.to) continue;
    const rate = (s.to - s.from) / s.seconds, needed = (s.to - at) / rate;
    if (left < needed) return at + left * rate;
    left -= needed;
    at = s.to;
  }
  return 1;
}

export function changeScenario(progress, from, to) {
  const { start, to: end } = chapterOf.inspection, length = end - start;
  if (progress <= start || from === to) return progress;
  const inside = clamp01((progress - start) / length), here = inspectionAt(inside, from), theirs = phaseStops(to);
  if (progress >= end && inspectionAt(1, to).complete === inspectionAt(1, from).complete) return progress;
  if (progress >= end && !inspectionAt(1, to).complete) return progress;
  const passed = phaseStops(from).filter(s => s.at <= inside).reverse(), shared = passed.find(s => theirs.some(t => t.phase === s.phase));
  const at = theirs.findLastIndex(t => t.phase === shared.phase), until = theirs[at + 1]?.at ?? 1;
  return start + length * mix(theirs[at].at, until, shared.phase === here.phase ? here.phaseProgress : 0.999);
}

function where(progress) {
  const p = clamp01(Number(progress) || 0), chapter = chapters.find(c => p < c.to) || chapters.at(-1);
  const travelling = p < chapter.start;
  return { p, chapter, travelling, travel: travelling ? (p - chapter.from) / (chapter.start - chapter.from) : 1,
    hold: travelling ? 0 : clamp01((p - chapter.start) / (chapter.to - chapter.start)) };
}
const through = (at, stop) => clamp01((at.p - chapterOf[stop].from) / (chapterOf[stop].to - chapterOf[stop].from));

// The visit fades a cut over a fixed share of a stop; its stops here have their own lengths, so that share is played in VEIL_SECONDS.
const veilShareOf = stop => VEIL_SECONDS / chapterOf[stop].hold;
const toVisitTime = (stop, hold) => {
  const v = veilShareOf(stop), s = VISIT_VEIL_SHARE;
  return hold < v ? hold / v * s : hold > 1 - v ? 1 - (1 - hold) / v * s : mix(s, 1 - s, (hold - v) / (1 - 2 * v));
};
const fromVisitTime = (stop, time) => {
  const v = veilShareOf(stop), s = VISIT_VEIL_SHARE;
  return time < s ? time / s * v : time > 1 - s ? 1 - (1 - time) / s * v : mix(v, 1 - v, (time - s) / (1 - 2 * s));
};

const inLeg = (leg, u) => mix(FREIGHT_LEG[leg][0], FREIGHT_LEG[leg][1], Math.min(u, 0.9999));
function freightProgress(at) {
  const { chapter: { stop }, hold } = at;
  if (stop === 'surface') return inLeg('surface', hold * CLIMB_FROM);
  if (stop === 'lift') return inLeg('surface', mix(CLIMB_FROM, 1, hold));
  if (stop === 'terminal') return inLeg('terminal', hold);
  if (stop === 'harbor') return inLeg('harbor', 0.78 * hold);
  if (stop === 'departure') return inLeg('harbor', mix(0.78, 1, through(at, stop)));
  if (stop === 'approach') return inLeg('yard', 0.2 * hold);
  if (stop === 'reveal') return inLeg('yard', mix(0.2, 0.36, through(at, stop)));
  if (stop === 'berth') return inLeg('yard', mix(0.36, 0.88, through(at, stop)));
  return stop === 'fabrication' ? inLeg('yard', mix(0.88, 1, part(at.p, chapterOf.fabrication.from, chapterOf.fabrication.start))) : 1;
}

const HANDLING = Object.fromEntries(YARD_HANDLING_PHASES.map(({ id, from, to }) => [id, { from, to }]));
const CARRY = { reachBy: 0.62, installFrom: 0.3 };
const FITTED_BY = 0.97;

export function yardLayout({ bounds, brow, focus, frame }) {
  const { min, max } = bounds, { extents, anchors, clearance_m: clearance } = frame;
  const shoulder = { y: max[1] + clearance, z: (min[2] + max[2]) / 2 - (max[2] - min[2]) * 0.4 };
  const deckY = extents.min[1] + clearance * 0.7, deckZ = max[2] + clearance + 10;
  const cargo = anchors.docking.cargo.position.toArray(), length = max[0] - min[0];
  const lineX = cargo[0] + 38;
  const setDown = [focus.min[0] - 8.4, max[1] + 0.4, focus.min[2] - 3.8];
  const stationSize = [TRAY.size[0], 0.255, TRAY.size[2]], station = stationLayout(stationSize);
  const inspection = [setDown[0] - 26.5, shoulder.y + 1.6, shoulder.z];
  return {
    berth: { position: [cargo[0], cargo[1] + 3.1, cargo[2]], approach: [0, 0, 1], up: [0, 1, 0] }, rackZ: 9.55,
    deck: { y: deckY, z: deckZ, from: lineX - 14, to: Math.min(lineX + 56, max[0] - length * 0.2) },
    fabrication: { min: [lineX - 13, deckY, deckZ - 5], max: [lineX + 13, deckY + 7.6, deckZ + 5] },
    joining: [lineX + 29, deckY + 3.35, deckZ], stand: [lineX + 38.5, deckY + 1.5, deckZ],
    inspection, station, setDown, feed_m: 2.6,
  };
}

const boxOf = (THREE, object) => {
  const all = new THREE.Box3(), one = new THREE.Box3();
  object.updateWorldMatrix(true, true);
  object.traverseVisible(o => { if (o.isMesh) all.union(one.setFromObject(o)); });
  return all;
};
const plain = b => ({ min: b.min.toArray(), max: b.max.toArray() });
const grown = ({ min, max }, by) => ({ min: min.map(v => v - by), max: max.map(v => v + by) });

function readShip(THREE, ship, idOf, component, port) {
  const bounds = new THREE.Box3(), brow = new THREE.Box3(), one = new THREE.Box3(), ring = new THREE.Box3(), followed = [];
  ship.updateWorldMatrix(true, true);
  ship.traverseVisible(o => {
    if (!o.isMesh) return;
    let named = o, id = idOf(o);
    while (!id && named !== ship && named.parent) { named = named.parent; id = idOf(named); }
    bounds.union(one.setFromObject(o));
    if (/^(Brow_|Shield_Rim$)/.test(id ?? '')) brow.union(one);
    if (id === port) ring.union(one);
    if (id === component) followed.push(o);
  });
  if (!followed.length) throw new RangeError(`yard scene: the ship has no visible part ${component}`);
  if (ring.isEmpty()) throw new RangeError(`yard scene: the ship has no visible port ${port}`);
  const position = ring.getCenter(new THREE.Vector3()), outward = position.clone().setX(0).normalize();
  outward.applyAxisAngle(new THREE.Vector3(1, 0, 0), -CLEAR_VIEW_OF_PORT.up_rad).applyAxisAngle(new THREE.Vector3(0, 1, 0), -CLEAR_VIEW_OF_PORT.aft_rad);
  return { bounds: plain(bounds), brow: plain(brow), followed, port: { position: position.toArray(), outward: outward.toArray() } };
}

// The followed component is one mesh of many small fixtures; each is found by the distance between them, much larger than one fixture.
function separateFixtures(THREE, meshes) {
  const FIXTURE_REACH_M = 0.6, found = [], v = new THREE.Vector3(), n = new THREE.Vector3(), normalMatrix = new THREE.Matrix3();
  for (const mesh of meshes) {
    const { position, normal } = mesh.geometry.attributes, owner = new Int32Array(position.count), index = mesh.geometry.index;
    normalMatrix.getNormalMatrix(mesh.matrixWorld);
    const first = found.length;
    for (let i = 0; i < position.count; i++) {
      v.fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld);
      let k = found.findIndex((f, at) => at >= first && f.seed.distanceTo(v) < FIXTURE_REACH_M);
      if (k < 0) { k = found.length; found.push({ seed: v.clone(), box: new THREE.Box3(), points: [], normals: [], renamed: new Map(), index: [] }); }
      const f = found[k];
      owner[i] = k;
      f.renamed.set(i, f.points.length / 3);
      f.points.push(v.x, v.y, v.z);
      n.fromBufferAttribute(normal, i).applyMatrix3(normalMatrix).normalize();
      f.normals.push(n.x, n.y, n.z);
      f.box.expandByPoint(v);
    }
    const count = index ? index.count : position.count;
    for (let i = 0; i < count; i++) { const vertex = index ? index.getX(i) : i, f = found[owner[vertex]]; f.index.push(f.renamed.get(vertex)); }
  }
  const centres = found.map(f => f.box.getCenter(new THREE.Vector3())), [sample] = found;
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(sample.points, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(sample.normals, 3));
  geometry.setIndex(sample.index);
  geometry.translate(...centres[0].clone().negate().toArray());
  return { geometry, centres, size: sample.box.getSize(new THREE.Vector3()) };
}

function createPen(THREE, own, materials) {
  const geometries = { box: own(new THREE.BoxGeometry(1, 1, 1)), strut: own(new THREE.CylinderGeometry(1, 1, 1, 6, 1, true)), drum: own(new THREE.CylinderGeometry(1, 1, 1, 20)), ball: own(new THREE.SphereGeometry(1, 12, 8)) };
  const up = new THREE.Vector3(0, 1, 0), v = a => new THREE.Vector3(...a);
  return function draw(parent, name, strokes) {
    const batches = new Map();
    const put = (shape, material, at, turn, size) => {
      const key = `${shape}:${material}`;
      if (!batches.has(key)) batches.set(key, []);
      batches.get(key).push(new THREE.Matrix4().compose(at, turn, size));
    };
    const pen = {
      box: (material, at, size) => put('box', material, v(at), new THREE.Quaternion(), v(size)),
      ball: (material, at, radius) => put('ball', material, v(at), new THREE.Quaternion(), v([radius, radius, radius])),
      rod: (material, from, to, radius, shape = 'strut') => {
        const start = v(from), along = v(to).sub(start), length = along.length();
        put(shape, material, start.addScaledVector(along, 0.5), new THREE.Quaternion().setFromUnitVectors(up, along.divideScalar(length)), v([radius, length, radius]));
      },
      truss: (from, to, sideways, depth, strut = depth * 0.055) => {
        const start = v(from), along = v(to).sub(start), length = along.length(), bays = Math.max(1, Math.round(length / (depth * 1.25)));
        along.divideScalar(length);
        const side = v(sideways).normalize().multiplyScalar(depth / 2), rise = new THREE.Vector3().crossVectors(along, side);
        const node = (bay, corner) => start.clone().addScaledVector(along, length * bay / bays)
          .addScaledVector(side, [1, -1, -1, 1][corner % 4]).addScaledVector(rise, [1, 1, -1, -1][corner % 4]).toArray();
        for (let c = 0; c < 4; c++) {
          pen.rod('structure', node(0, c), node(bays, c), strut);
          for (let bay = 0; bay <= bays; bay++) {
            pen.rod('structure', node(bay, c), node(bay, c + 1), strut * 0.6);
            if (bay < bays) pen.rod('structure', node(bay, c + bay % 2), node(bay + 1, c + 1 - bay % 2), strut * 0.6);
          }
        }
      },
      workLamp: (at, towards) => {
        const aim = v(towards).sub(v(at)).normalize(), front = v(at).addScaledVector(aim, 0.3).toArray();
        pen.rod('dark', at, front, 0.34, 'drum');
        pen.rod('lamp', front, v(front).addScaledVector(aim, 0.05).toArray(), 0.29, 'drum');
      },
    };
    strokes(pen);
    for (const [key, matrices] of batches) {
      const [shape, material] = key.split(':'), mesh = own(new THREE.InstancedMesh(geometries[shape], materials[material], matrices.length));
      matrices.forEach((m, i) => mesh.setMatrixAt(i, m));
      mesh.computeBoundingSphere();
      mesh.name = `${name}:${key}`;
      parent.add(mesh);
    }
  };
}

function drawYardStructure(pen, layout, frame) {
  const { deck, berth, rackZ, inspection, station, setDown, feed_m: feed, fabrication, joining, stand } = layout, { extents } = frame;
  const ribTop = deck.y, ribDepth = frame.clearance_m * 0.6, keelY = ribTop - ribDepth / 2, wallZ = extents.min[2] + ribDepth * 1.3;
  const reachZ = deck.z + 5.4, rootZ = deck.z - 28;
  for (let k = 0; k <= 3; k++) { const x = mix(deck.from, deck.to, k / 3); pen.truss([x, keelY - ribDepth * 0.1, rootZ], [x, keelY - ribDepth * 0.1, reachZ], [1, 0, 0], ribDepth * 0.8); }
  for (const z of [deck.z - 4.4, deck.z + 4.4]) pen.truss([deck.from - 1, ribTop - 0.55, z], [deck.to + 1, ribTop - 0.55, z], [0, 0, 1], 0.9);
  const walkZ = deck.z - 6.4;
  pen.box('deck', [(deck.from + deck.to) / 2, ribTop - 0.15, walkZ], [deck.to - deck.from, 0.12, 1.3]);
  for (const height of [0.55, 1.1]) pen.rod('service', [deck.from, ribTop - 0.1 + height, walkZ - 0.6], [deck.to, ribTop - 0.1 + height, walkZ - 0.6], 0.035);
  for (let x = deck.from; x <= deck.to + 0.01; x += (deck.to - deck.from) / 24) pen.rod('service', [x, ribTop - 0.1, walkZ - 0.6], [x, ribTop + 1, walkZ - 0.6], 0.03);
  for (const offset of [0, 0.35, 0.7]) pen.rod(['hull', 'service', 'dark'][offset / 0.35], [deck.from, ribTop - 1.15, deck.z - 5.1 - offset], [deck.to, ribTop - 1.15, deck.z - 5.1 - offset], 0.12);

  const mastTop = ribTop + 11;
  const lampTargets = [[fabrication.min[0] - 1.2, mix(fabrication.min[0], fabrication.max[0], 0.4)], [fabrication.max[0] + 3, joining[0]], [stand[0] + 5, joining[0] + 2]];
  for (const [x, aim] of lampTargets) {
    pen.truss([x, ribTop, deck.z - 6.4], [x, mastTop, deck.z - 6.4], [1, 0, 0], 0.7);
    for (const s of [-0.6, 0.6]) pen.workLamp([x + s, mastTop + 0.3, deck.z - 6.1], [aim + s * 6, ribTop + 2, deck.z]);
  }
  for (const s of [-1, 1]) pen.rod('structure', [joining[0] + s * 1.6, ribTop - 0.2, deck.z], [joining[0] + s * 1.6, joining[1] - 3.15, deck.z], 0.16);
  pen.box('dark', [stand[0], stand[1] - 0.26, stand[2]], [2.7, 0.14, 1.9]);
  for (const x of [-1, 1]) for (const z of [-0.7, 0.7]) pen.rod('structure', [stand[0] + x, ribTop - 0.2, stand[2] + z], [stand[0] + x, stand[1] - 0.3, stand[2] + z], 0.09);

  const berthX = berth.position[0], berthY = berth.position[1], pierZ = berth.position[2], pierTop = extents.min[1] + frame.clearance_m * 0.7;
  const railY = berthY + 12, railZ = pierZ + 2;
  pen.truss([berthX - rackZ - 9.5, railY, railZ], [berthX + rackZ + 9.5, railY, railZ], [0, 0, 1], 2);
  for (const s of [-1, 1]) {
    pen.truss([berthX + s * (rackZ + 8.5), railY - 1, railZ], [berthX + s * (rackZ + 5), pierTop - 0.8, pierZ - 1.4], [0, 0, 1], 1.4);
    pen.workLamp([berthX + s * (rackZ + 8.5), railY - 1.6, railZ - 1.4], [berthX + s * rackZ, berthY, pierZ - 7]);
  }
  pen.rod('dark', [berthX, berthY - 3.1, pierZ - 1.5], [berthX, berthY - 3.1, pierZ - 0.05], 1.5, 'drum');
  for (let k = 0; k < 3; k++) { const a = Math.PI * (0.5 + 2 * k / 3); pen.rod('service', [berthX + 1.4 * Math.cos(a), berthY - 3.1 + 1.4 * Math.sin(a), pierZ - 0.6], [berthX + 3.2 * Math.cos(a), berthY - 3.1 + 3.2 * Math.sin(a), pierZ - 0.1], 0.13); }
  for (const s of [-1, 1]) for (const side of [-1.8, 1.8]) {
    const half = s < 0 ? 1.8 : 1.2;
    pen.box('service', [berthX + s * rackZ + side * half / 1.8, berthY - half - 0.3, pierZ - 7], [0.4, 0.32, 4.4]);
    for (const z of [-1.5, 1.5]) pen.rod('structure', [berthX + s * rackZ + side * half / 1.8, berthY - half - 0.46, pierZ - 7 + z], [berthX + s * rackZ + Math.sign(side) * 0.9, pierTop - 0.3, pierZ - 7 + z], 0.12);
  }

  const [ix, iy, iz] = inspection, west = ix + station.inbound - 2, east = ix + station.release + feed + 1.8, wallTop = mix(extents.min[1], extents.max[1], 0.72);
  for (const x of [west + 1.2, east - 1.2]) {
    pen.truss([x, wallTop, wallZ], [x, iy - 2.2, wallZ], [1, 0, 0], 2.2);
    pen.truss([x, iy - 2.2, wallZ - 1.1], [x, iy - 2.2, iz + 2.4], [1, 0, 0], 2.2);
  }
  for (const z of [iz - 1.3, iz + 1.3]) pen.truss([east - feed - 1.4, iy - 0.5, z], [east, iy - 0.5, z], [0, 0, 1], 0.7);
  for (const z of [-0.28, 0.28]) pen.box('hull', [ix + station.release + feed / 2 + 0.9, iy + 0.12, iz + z * TRAY.size[2]], [feed + 1.6, 0.16, 0.09]);
  pen.truss([west, iy - 0.9, iz + 2.2], [east, iy - 0.9, iz + 2.2], [0, 0, 1], 0.8);
  for (const x of [ix - 5.4, ix + 8.4]) {
    pen.truss([x, iy - 1.2, iz - 6.6], [x, iy + 7, iz - 6.6], [1, 0, 0], 0.6);
    pen.truss([x, iy - 2.2, iz - 6.6], [x, iy - 2.2, iz - 4.6], [1, 0, 0], 0.6);
    pen.workLamp([x, iy + 7.3, iz - 6.3], [ix + 1, iy + 0.8, iz]);
  }

  const [sx, sy, sz] = setDown, bracketY = sy - 1.6;
  pen.truss([sx, wallTop, wallZ], [sx, bracketY, wallZ], [1, 0, 0], 2);
  pen.truss([sx, bracketY, wallZ - 1], [sx, bracketY, sz - 1.4], [1, 0, 0], 1.6);
  pen.box('deck', [sx, sy - 0.32, sz - 1.02], [3, 0.9, 0.16]);
  for (const s of [-1, 1]) pen.rod('structure', [sx + s * 0.7, bracketY + 0.6, sz - 2.2], [sx + s * 1.2, sy - 0.1, sz - 1.1], 0.09);
  pen.box('service', [sx - 2.35, sy - 1.55, sz - 0.4], [1, 0.1, 1.1]);
  pen.rod('structure', [sx - 0.8, bracketY - 0.4, sz - 1.8], [sx - 2.35, sy - 1.6, sz - 0.5], 0.1);
}

function drawCarrierSupports(pen, rails, extents, structureZ) {
  const beamY = rails.max[1] + 1.6, beyondTravel_m = 1.1;
  for (const [end, x] of [[rails.min[0], rails.min[0] - beyondTravel_m], [rails.max[0], rails.max[0] + beyondTravel_m]]) {
    pen.truss([x, mix(extents.min[1], extents.max[1], 0.72), structureZ], [x, beamY, structureZ], [1, 0, 0], 1.6);
    pen.truss([x, beamY, structureZ - 0.8], [x, beamY, rails.max[2]], [1, 0, 0], 1.2);
    for (const z of [rails.min[2] + 0.2, rails.max[2] - 0.2]) {
      pen.box('structure', [(end + x) / 2, rails.min[1] + 0.3, z], [beyondTravel_m + 0.4, 0.5, 0.3]);
      pen.box('structure', [x, (rails.min[1] + beamY) / 2, z], [0.4, beamY - rails.min[1], 0.3]);
    }
  }
}

function drawCourier(pen) {
  pen.box('hull', [0, 0.95, 0], [1.7, 0.75, 1.1]);
  pen.box('dark', [0, 0.5, 0], [2.9, 0.16, 0.5]);
  for (const x of [-1, 1]) {
    pen.box('service', [x * 1.32, 0.2, 0], [0.14, 0.62, 0.62]);
    pen.box('service', [x * 1.24, -0.14, 0], [0.22, 0.05, 0.62]);
    for (const z of [-1, 1]) {
      pen.rod('structure', [x * 0.7, 1, z * 0.4], [x * 1.5, 1.35, z * 1.25], 0.05);
      pen.box('dark', [x * 1.55, 1.38, z * 1.3], [0.3, 0.3, 0.3]);
      pen.ball('hull', [x * 0.45, 1.45, z * 0.3], 0.32);
    }
  }
  pen.ball('lamp', [0, 1.02, 0.58], 0.1);
}

function drawSetter(pen) {
  pen.box('hull', [-0.2, 0, 0], [0.34, 1.0, 0.62]);
  pen.box('dark', [-0.4, 0, 0], [0.1, 0.7, 0.44]);
  for (const y of [-1, 1]) for (const z of [-1, 1]) pen.box('service', [-0.2, y * 0.52, z * 0.3], [0.2, 0.14, 0.14]);
  pen.ball('lamp', [0, 0, 0.33], 0.05);
}

const facingQuaternion = (THREE, up, facing) => {
  const y = new THREE.Vector3(...up).normalize(), back = new THREE.Vector3(...facing).negate();
  back.addScaledVector(y, -back.dot(y)).normalize();
  return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(y, back), y, back));
};

// The visitor route's suited worker, repeated at every place where the frame stands a simple figure.
function repeatFigure(THREE, own, figure, slots) {
  const group = new THREE.Group(), byMaterial = new Map(), matrix = new THREE.Matrix4();
  figure.updateMatrix();
  figure.children.forEach(mesh => {
    mesh.updateMatrix();
    const geometry = mesh.geometry.clone().applyMatrix4(mesh.matrix);
    if (!byMaterial.has(mesh.material)) byMaterial.set(mesh.material, []);
    byMaterial.get(mesh.material).push(geometry);
  });
  for (const [material, pieces] of byMaterial) {
    const merged = own(new THREE.BufferGeometry()), index = [];
    let offset = 0;
    for (const piece of pieces) { for (const i of piece.index.array) index.push(i + offset); offset += piece.attributes.position.count; }
    for (const name of ['position', 'normal']) merged.setAttribute(name, new THREE.Float32BufferAttribute(pieces.flatMap(p => [...p.attributes[name].array]), 3));
    merged.setIndex(index);
    pieces.forEach(p => p.dispose());
    const mesh = own(new THREE.InstancedMesh(merged, material, slots.length));
    slots.forEach((slot, i) => mesh.setMatrixAt(i, matrix.compose(new THREE.Vector3(...slot.position), facingQuaternion(THREE, slot.up, slot.facing), new THREE.Vector3(1, 1, 1))));
    mesh.computeBoundingSphere();
    group.add(mesh);
  }
  return group;
}

function createSky(THREE, own) {
  const sky = new THREE.Group(), DISTANCE_M = 9000, STARS = 900;
  sky.name = 'YARD_SKY';
  const noise = k => { const s = Math.sin(k * 127.1) * 43758.5453; return s - Math.floor(s); };
  const stars = [], shades = [];
  for (let i = 0; i < STARS; i++) {
    const y = 2 * noise(i + 1) - 1, a = 2 * Math.PI * noise(i + 5000), r = Math.sqrt(1 - y * y), shade = 0.25 + 0.75 * noise(i + 9000) ** 4;
    stars.push(r * Math.cos(a) * DISTANCE_M, y * DISTANCE_M, r * Math.sin(a) * DISTANCE_M);
    shades.push(shade, shade, shade);
  }
  const points = own(new THREE.BufferGeometry());
  points.setAttribute('position', new THREE.Float32BufferAttribute(stars, 3));
  points.setAttribute('color', new THREE.Float32BufferAttribute(shades, 3));
  const field = new THREE.Points(points, own(new THREE.PointsMaterial({ size: 1.6, sizeAttenuation: false, vertexColors: true, depthWrite: false, toneMapped: false })));
  const radius = DISTANCE_M * 0.13, moonShape = own(new THREE.IcosahedronGeometry(radius, 40)), { position } = moonShape.attributes, tint = [];
  const p = new THREE.Vector3();
  const wave = (x, y, z) => Math.sin(x * 2.1 + 1.3 * Math.sin(y * 1.7)) * Math.sin(y * 2.4 + z) * Math.sin(z * 1.9 + 0.8 * Math.sin(x * 2.6));
  const craters = Array.from({ length: 90 }, (_, k) => {
    const y = 2 * noise(k + 300) - 1, a = 2 * Math.PI * noise(k + 700), r = Math.sqrt(1 - y * y);
    return { at: new THREE.Vector3(r * Math.cos(a), y, r * Math.sin(a)), size: 0.03 + 0.13 * noise(k + 1100) ** 3 };
  });
  for (let i = 0; i < position.count; i++) {
    p.fromBufferAttribute(position, i).divideScalar(radius);
    const maria = smooth(clamp01(0.5 + 1.6 * wave(p.x + 0.4, p.y, p.z))), grain = wave(p.x * 9, p.y * 9, p.z * 9);
    const relief = craters.reduce((sum, { at, size }) => { const d = p.distanceTo(at) / size; return d > 1.5 ? sum : sum + (d < 0.85 ? -0.07 : 0.09 * (1.5 - d) / 0.65); }, 0);
    const shade = 0.2 + 0.2 * maria + 0.035 * grain + relief;
    tint.push(shade, shade * 0.98, shade * 0.94);
  }
  moonShape.setAttribute('color', new THREE.Float32BufferAttribute(tint, 3));
  const moon = new THREE.Mesh(moonShape, own(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 0 })));
  moon.name = 'YARD_MOON';
  moon.position.set(-0.52, -0.1, -0.85).normalize().multiplyScalar(DISTANCE_M);
  for (const o of [field, moon]) { o.renderOrder = -10; o.frustumCulled = false; }
  sky.add(field, moon);
  return { sky, moon };
}

export function createYardScene(THREE, { ship, idOf, component = 'Brow_Panel_Fixtures_02', port = 'Dock_Primary_Capture_Ring', parts = null, createFigure = null }) {
  const { bounds, brow, followed, port: airlock } = parts ?? readShip(THREE, ship, idOf, component, port);
  const owned = new Set(), own = x => { owned.add(x); return x; };
  const group = new THREE.Group();
  group.name = 'LUNA_YARD';
  const yard = new THREE.Group();
  yard.name = 'LUNA_YARD_FACTORY';
  group.add(yard);
  const metal = (color, roughness, metalness, extra) => own(new THREE.MeshStandardMaterial({ color, roughness, metalness, ...extra }));
  const M = { structure: metal(COLORS.structure, 0.55, 0.45), deck: metal(COLORS.deck, 0.75, 0.3), service: metal(COLORS.service, 0.55, 0.2), hull: metal(COLORS.hull, 0.55, 0.15),
    dark: metal(COLORS.dark, 0.6, 0.35), lamp: own(new THREE.MeshBasicMaterial({ color: COLORS.lamp, toneMapped: false })), tray: metal(0x4a5563, 0.6, 0.4),
    followed: metal(COLORS.followed, 0.42, 0.45, { emissive: 0x3a2508, emissiveIntensity: 0.6 }) };
  const draw = createPen(THREE, own, M);

  const fixtures = separateFixtures(THREE, followed), count = fixtures.centres.length;
  own(fixtures.geometry);
  const focus = followed.reduce((all, mesh) => all.expandByObject(mesh), new THREE.Box3());
  const frame = createYardFrame(THREE, { bounds, brow, focus: plain(focus) });
  const layout = yardLayout({ bounds, brow, focus: plain(focus), frame });

  // ---- cargo and workshop ----------------------------------------------------------------------------------------------------------
  const receive = { lot: [-7, 0, -layout.rackZ], module: [-7, 0, layout.rackZ] };
  const freight = createFreight(THREE, { yard: { berth: layout.berth, receive, drawStandIn: false } }), freightAt = freightPlan({ receive }).at;
  const fabrication = createYardFabrication(THREE, { bounds: layout.fabrication });

  // ---- the followed set in its one tray ----------------------------------------------------------------------------------------------
  const tray = new THREE.Group();
  tray.name = 'TRACKED_SET';
  tray.userData = { lot: LOT, component };
  const plate = new THREE.Mesh(own(new THREE.BoxGeometry(...TRAY.size)), M.tray);
  plate.position.y = TRAY.size[1] / 2;
  const set = own(new THREE.InstancedMesh(fixtures.geometry, M.followed, count));
  set.name = 'TRACKED_FIXTURES';
  set.frustumCulled = false;
  const postUp = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.PI / 2), still = new THREE.Quaternion(), unit = new THREE.Vector3(1, 1, 1);
  // One setter takes one block of the tray, the first to leave nearest the shield, so none crosses another's way.
  const shieldAxis = [(brow.min[1] + brow.max[1]) / 2, (brow.min[2] + brow.max[2]) / 2], rim = (brow.max[1] - brow.min[1]) / 2;
  const rowCount = Math.ceil(count / ROW_LENGTH);
  const polar = c => { const y = c.y - shieldAxis[0], z = c.z - shieldAxis[1]; return { angle: Math.atan2(z, y), radius: Math.hypot(y, z) }; };
  const inOrder = fixtures.centres.map((centre, i) => ({ centre, i, ...polar(centre) })).sort((a, b) => a.angle - b.angle);
  const rowOf = [];
  inOrder.forEach(({ i }, n) => { rowOf[i] = Math.floor(n / ROW_LENGTH); });
  const seats = inOrder.map(({ i }, n) => ({ i, slot: n % ROW_LENGTH })).sort((a, b) => a.i - b.i).map(({ i, slot }) => new THREE.Vector3(
    ((TRAY.columns / 2 - 1 - rowOf[i]) * 2 + slot % 2 - (TRAY.columns - 1) / 2) * TRAY.pitch[0], TRAY.size[1] + fixtures.size.x / 2, (Math.floor(slot / 2) - (TRAY.rows - 1) / 2) * TRAY.pitch[1]));
  const matrix = new THREE.Matrix4();
  const seatAll = () => { seats.forEach((seat, i) => set.setMatrixAt(i, matrix.compose(seat, postUp, unit))); set.instanceMatrix.needsUpdate = true; };
  seatAll();
  tray.add(plate, set);

  const { inspection: stationAt, station, setDown, feed_m: feed } = layout, trayHeight = TRAY.size[1] + fixtures.size.x;
  const release = [stationAt[0] + station.release + feed, stationAt[1] + station.deck + trayHeight / 2, stationAt[2]];
  const boomTop = new THREE.Box3().setFromObject(frame.group.getObjectByName('yard-frame:deck'));
  const worksiteY = frame.anchors.observation.worksite.position.y + 2.6;
  const carryOver = new THREE.Box3(new THREE.Vector3(release[0], boomTop.min.y, -1), new THREE.Vector3(setDown[0], worksiteY, 1));
  const handling = createYardHandling(THREE, { payload: tray, keepClear: [carryOver],
    cradle: { position: new THREE.Vector3(...release), quaternion: still.clone() },
    receiver: { position: new THREE.Vector3(setDown[0], setDown[1], setDown[2] - TRAY.size[2] / 2), quaternion: still.clone() },
    work: { position: new THREE.Vector3(...layout.joining), quaternion: still.clone() } });
  const onCarrier = { parent: tray.parent, position: tray.position.clone() };
  handling.group.getObjectByName('YARD_HANDLING_CRADLE').visible = false;

  const cracked = count - 1, flange = 0.025;
  const inspection = createYardInspection(THREE, { payload: tray, lot: LOT, items: seats.map(({ x, z }) => ({ x, z, radius: 0.16 })), flawAt: [seats[cracked].x, TRAY.size[1] + flange, seats[cracked].z] });
  inspection.group.position.set(...stationAt);
  const onPallet = { parent: tray.parent, position: tray.position.clone() }, pallet = inspection.group.getObjectByName('INSPECTION_CARRIER');
  const scannedMaterials = new Map([[plate, plate.material], [set, set.material]]), plainMaterials = new Map([[plate, M.tray], [set, M.followed]]);
  const gives = ({ parent, position }, materials) => {
    if (tray.parent !== parent) parent.add(tray);
    tray.position.copy(position);
    for (const [mesh, material] of materials) mesh.material = material;
  };

  // ---- the courier that takes the tray from the workshop to the scanner -----------------------------------------------------------------
  const courier = new THREE.Group();
  courier.name = 'TRAY_COURIER';
  draw(courier, 'courier', drawCourier);
  const inbound = [stationAt[0] + station.inbound, stationAt[1] + station.deck, stationAt[2]], [standX, standY, standZ] = layout.stand;
  const overTop = Math.max(bounds.max[1] + frame.clearance_m, stationAt[1]) + 10;
  const flight = new THREE.CatmullRomCurve3([layout.stand, [standX, standY + 6, standZ], [mix(standX, inbound[0], 0.4), mix(standY, overTop, 0.62), standZ + 4],
    [mix(standX, inbound[0], 0.78), overTop + 4, mix(standZ, inbound[2], 0.3)], [inbound[0], overTop, inbound[2]], inbound].map(p => new THREE.Vector3(...p)), false, 'centripetal');
  const inFlight = { parent: courier, position: new THREE.Vector3(0, -0.12, 0) };
  courier.userData.grip_m = -inFlight.position.y;

  // ---- the setters that place the fixtures: each carries one row of six behind the shield, between its two truss layers ------------------
  const hub = new THREE.Vector3(setDown[0], setDown[1] + 1.5, setDown[2]);
  const setters = Array.from({ length: rowCount }, (_, row) => {
    const stops = inOrder.slice(row * ROW_LENGTH, (row + 1) * ROW_LENGTH).sort((a, b) => b.radius - a.radius);
    const { angle } = stops[Math.floor(stops.length / 2)], behind = brow.min[0] - 0.35;
    const at = (x, radius) => new THREE.Vector3(x, shieldAxis[0] + radius * Math.cos(angle), shieldAxis[1] + radius * Math.sin(angle));
    const across = ((rowCount - 1) / 2 - row) * 1.5, load = hub.clone().add(new THREE.Vector3(across, 0.9, 0)), wait = hub.clone().add(new THREE.Vector3(across, 1.6, 3.4));
    const aside = new THREE.Vector3(mix(load.x, behind, 0.5), load.y + 1 + row * 0.8, load.z);
    const enter = [load, aside, at(behind, rim * 1.12), at(behind, rim * 0.872), at(behind + rim * 0.055, rim * 0.826)];
    const corridor = stops.map(({ centre }) => centre.clone().setX(centre.x - SETTER_CLEAR_OF_SKIN_M));
    return { stops, wait, load, enter: [...enter, corridor[0]], corridor, group: null };
  });
  const lengthsOf = points => points.slice(1).map((p, i) => p.distanceTo(points[i]));
  function alongLine(points, k, target) {
    const lengths = lengthsOf(points), total = lengths.reduce((a, b) => a + b, 0);
    let left = clamp01(k) * total, i = 0;
    while (i < lengths.length - 1 && left > lengths[i]) left -= lengths[i++];
    return target.lerpVectors(points[i], points[i + 1], lengths[i] ? Math.min(1, left / lengths[i]) : 1);
  }
  const reachRods = own(new THREE.InstancedMesh(own(new THREE.CylinderGeometry(0.035, 0.035, 1, 8).rotateZ(Math.PI / 2)), M.dark, rowCount));
  reachRods.name = 'SETTER_REACH';
  reachRods.frustumCulled = false;
  setters.forEach((setter, i) => { setter.group = new THREE.Group(); setter.group.name = `SETTER_${i + 1}`; draw(setter.group, 'setter', drawSetter); });
  const magazineSeat = k => new THREE.Vector3(0.1, (k % 3 - 1) * 0.35, (k < 3 ? -1 : 1) * 0.17);
  const SETTER_TIMES = { over: 0.06, load: 0.14, inside: 0.36, placed: 0.84 };

  const setterTime = (progress, row) => { const delay = row * 0.03; return clamp01((progress - delay) / (1 - delay - (rowCount - 1 - row) * 0.02)); };

  function placeFixtures(progress) {
    const trayWorld = new THREE.Matrix4().makeTranslation(setDown[0], setDown[1] - trayHeight / 2, setDown[2]), toTray = trayWorld.clone().invert();
    const seated = new THREE.Vector3(), beside = new THREE.Vector3(), beforeSeat = new THREE.Vector3(0.9, -0.3, 0);
    const body = new THREE.Vector3(), from = new THREE.Vector3(), to = new THREE.Vector3(), turn = new THREE.Quaternion(), world = new THREE.Matrix4();
    let placed = 0;
    setters.forEach((setter, row) => {
      const k = setterTime(progress, row);
      const load = smooth(part(k, SETTER_TIMES.over, SETTER_TIMES.load)), inside = part(k, SETTER_TIMES.load, SETTER_TIMES.inside), work = part(k, SETTER_TIMES.inside, SETTER_TIMES.placed) * setter.stops.length;
      const at = Math.min(setter.stops.length - 1, Math.floor(work)), step = work - at, out = part(k, SETTER_TIMES.placed, 1);
      let reach = 0;
      if (k <= SETTER_TIMES.over) body.lerpVectors(setter.wait, setter.load, smooth(k / SETTER_TIMES.over));
      else if (k <= SETTER_TIMES.inside) alongLine(setter.enter, smooth(inside), body);
      else if (out > 0) alongLine([...setter.corridor].reverse().concat([...setter.enter].reverse().slice(1)), smooth(out), body);
      else {
        body.lerpVectors(setter.corridor[at], setter.corridor[Math.min(at + 1, setter.corridor.length - 1)], smooth(part(step, 0.68, 1)));
        reach = smooth(part(step, 0, 0.3)) * (1 - smooth(part(step, 0.42, 0.66)));
      }
      setter.group.position.copy(body);
      const nearest = SETTER_CLEAR_OF_SKIN_M - fixtures.size.x / 2 - 0.02, extended = mix(0.05, nearest, reach);
      reachRods.setMatrixAt(row, world.compose(from.set(body.x + extended / 2, body.y, body.z), still, to.set(extended, 1, 1)));
      setter.stops.forEach(({ centre, i }, n) => {
        const done = work > n + 0.36 || out > 0, handling = !done && at === n && k > SETTER_TIMES.inside, seat = magazineSeat(n);
        if (done) { placed++; to.copy(centre); turn.copy(still); }
        else {
          to.copy(body).add(seat);
          if (handling) { to.y = mix(to.y, centre.y, Math.min(1, reach * 6)); to.z = mix(to.z, centre.z, Math.min(1, reach * 6)); to.x = mix(to.x, centre.x, reach); }
          from.copy(seats[i]).applyMatrix4(trayWorld);
          if (load < 1) { seated.copy(to); beside.copy(to).add(beforeSeat); to.lerpVectors(from, beside, Math.min(1, load * 1.5)); if (load > 2 / 3) to.lerpVectors(beside, seated, load * 3 - 2); }
          turn.slerpQuaternions(postUp, still, Math.min(1, load * 1.5));
        }
        set.setMatrixAt(i, world.compose(to, turn, unit).premultiply(toTray));
      });
    });
    reachRods.instanceMatrix.needsUpdate = set.instanceMatrix.needsUpdate = true;
    return placed;
  }

  // ---- structure, people, sky and light ------------------------------------------------------------------------------------------------
  const structure = new THREE.Group();
  structure.name = 'YARD_WORK_ZONES';
  draw(structure, 'yard', pen => {
    drawYardStructure(pen, layout, frame);
    drawCarrierSupports(pen, plain(boxOf(THREE, handling.group.getObjectByName('CARRIER_RAILS'))), frame.extents, frame.extents.min[2] + frame.clearance_m * 0.8);
  });
  yard.add(frame.group, fabrication.group, handling.group, inspection.group, structure, courier, reachRods, ...setters.map(s => s.group));
  group.add(freight.group);

  const joiningBox = boxOf(THREE, handling.group.getObjectByName('YARD_HANDLING_STATION'));
  const cells = { fabrication: layout.fabrication, joining: plain(joiningBox), inspection: plain(boxOf(THREE, inspection.group)) };
  const [berthX, berthY, berthZ] = layout.berth.position;
  const cargoVolume = { id: 'cargo', ...box(berthX - 18, berthX + 18, berthY - 9, berthY + 14, berthZ - 12, berthZ + 29) };
  const worksite = frame.anchors.observation.worksite;
  const cabin = time => { const [, height] = freightAt(inLeg('surface', mix(CLIMB_FROM, 1, fromVisitTime('lift', time)))).movers.climber; return height; };
  const visit = createYardVisit(THREE, {
    surface: { trainee: [-22, 1.1, 20], liftBase: [0, 2.5, 0], floor: 0, climber: time => freightAt(inLeg('surface', CLIMB_FROM * fromVisitTime('surface', time))).movers.climber },
    lift: { window: time => [7.6, cabin(time) + 2, 3], outlook: time => { const away_m = 55 * 7 ** time; return [away_m, 0, away_m * 0.22]; } },
    harbor: { transfer: box(-19, 24, -7, 13, -33, 33), dock: { position: [-15, 3.6, 26], outward: [0, 1, 0] }, outward: [0.6, 0.8, 0], volumes: [{ id: 'cranes', ...box(-6, 34, -8, 14, -36, 36) }] },
    yard: { ship: bounds, envelope: frame.extents, berth: { position: frame.anchors.docking.visitor.position.toArray(), outward: [0, 0, 1] }, outward: [0, 0, 1],
      fabrication: cells.fabrication, handling: grown(cells.joining, 0.4), inspection: cells.inspection,
      installation: { ...plain(focus), outward: [-1, 0, 0] }, worksite: { position: worksite.position.toArray(), direction: setDown.map((v, i) => v + [1.2, 0.2, 0.6][i] - worksite.position.getComponent(i)) },
      worker: { position: [setDown[0] - 2.35, setDown[1] - 1.5, setDown[2] - 0.4], outward: [0, 1, 0] }, airlock, solids: [brow],
      volumes: [cargoVolume, ...Object.entries(cells).map(([id, cell]) => ({ id, ...grown(cell, 0.5) }))] },
  });
  group.add(visit.group);

  const visitorWorker = visit.group.getObjectByName('Visit_Worker'), framePeople = ['people', 'helmets'].map(name => frame.group.getObjectByName(`yard-frame:${name}`));
  const slots = Array.from({ length: framePeople[0].count }, (_, i) => {
    framePeople[0].getMatrixAt(i, matrix);
    const at = new THREE.Vector3().setFromMatrixPosition(matrix);
    return { position: [at.x, at.y - FRAME_FIGURE_BODY_M / 2, at.z], up: [0, 1, 0], facing: at.z > 0 ? [0, 0, -1] : [1, 0, 0.3] };
  });
  for (const x of [layout.fabrication.min[0] + 6, layout.fabrication.max[0] - 3, layout.joining[0] - 3]) slots.push({ position: [x, layout.deck.y - 0.09, layout.deck.z - 6.4], up: [0, 1, 0], facing: [0.2, 0, 1] });
  framePeople.forEach(mesh => { mesh.visible = false; });
  const crew = createFigure ? new THREE.Group() : repeatFigure(THREE, own, visitorWorker, slots);
  if (createFigure) {
    slots.forEach(slot => { const figure = createFigure(slot); figure.position.set(...slot.position); figure.quaternion.copy(facingQuaternion(THREE, slot.up, slot.facing)); crew.add(figure); });
    const figure = createFigure({ role: 'fitter' });
    visitorWorker.children.forEach(part => { part.visible = false; });
    visitorWorker.add(figure);
  }
  crew.name = 'YARD_CREW';
  yard.add(crew);

  const { sky, moon } = createSky(THREE, own);
  group.add(sky);
  const light = new THREE.Group();
  light.name = 'YARD_LIGHT';
  const sun = new THREE.DirectionalLight(0xfff6ea, 3.4), shade = new THREE.HemisphereLight(0x9fb2c8, 0x3a3530, 0.32);
  const workLamps = [0, 1].map(() => new THREE.SpotLight(0xffe0b4, 0, 0, 0.7, 0.6, 0));
  light.add(sun, sun.target, shade, ...workLamps.flatMap(l => [l, l.target]));
  group.add(light);
  const SUN = { yard: [0.62, 0.66, 0.42], surface: [0.75, 0.42, 0.5], terminal: [0.4, 0.5, 0.76], harbor: [0.62, 0.66, 0.42] };
  const middle = b => mix3(b.min, b.max, 0.5);
  const LAMPS = { fabrication: middle(cells.fabrication), handling: middle(cells.joining), inspection: middle(cells.inspection), installation: setDown };
  function lightFor(sceneName, stop) {
    sun.position.set(...SUN[sceneName]);
    const subject = LAMPS[stop] ?? setDown;
    workLamps.forEach((lamp, i) => {
      lamp.intensity = LAMPS[stop] ? 1.5 : 0;
      const side = i ? 1 : -1;
      lamp.position.set(subject[0] + side * 13, subject[1] + 9, subject[2] - 6 + i * 3);
      lamp.target.position.set(...subject);
    });
  }

  const cabinWindow = new THREE.Group();
  cabinWindow.name = 'LIFT_WINDOW';
  draw(cabinWindow, 'window', pen => {
    for (const y of [-1, 1]) pen.box('dark', [0, y * 1.1, 0], [2.6, 0.24, 0.1]);
    for (const x of [-1, 1]) pen.box('dark', [x * 1.1, 0, 0], [0.24, 2.4, 0.1]);
    pen.box('dark', [0.3, 0, 0], [0.05, 2.2, 0.06]);
    pen.box('hull', [0, -0.95, 0.03], [2.4, 0.05, 0.08]);
    for (const x of [-0.7, 0.7]) pen.box('lamp', [x, 0.965, 0.03], [0.3, 0.012, 0.02]);
  });
  group.add(cabinWindow);
  function frameWindow(pose, aspect = 16 / 9) {
    const away_m = 1.5, half = away_m * Math.tan(pose.fov * Math.PI / 360);
    cabinWindow.rotation.set(pose.pitch, pose.yaw, 0, 'YXZ');
    cabinWindow.position.set(0, 0, -away_m).applyEuler(cabinWindow.rotation).add(new THREE.Vector3(...pose.eye));
    cabinWindow.scale.set(half * aspect, half, 1);
  }

  // ---- the ship, shown at the yard only ----------------------------------------------------------------------------------------------
  const shipWas = { visible: ship.visible, followed: followed.map(mesh => ({ mesh, visible: mesh.visible, material: mesh.material })) };
  followed.forEach(mesh => { mesh.material = M.followed; });

  // ---- one pose per progress -----------------------------------------------------------------------------------------------------------
  const visitStops = Object.fromEntries(visit.stops.map((s, i) => [s.id, { ...s, leave: i ? visit.stops[i - 1].at : 0, end: visit.stops[i + 1] && visit.stops[i + 1].place !== s.place ? visit.stops[i + 1].start : s.at }]));
  const stopInfo = chapters.map(c => c.stop === 'terminal' ? { id: 'terminal', place: 'lift', stage: 'freight', caption: TERMINAL_CAPTION } : { id: c.stop, place: visitStops[c.stop].place, stage: visitStops[c.stop].stage, caption: visitStops[c.stop].caption });
  const captionFor = (index, override) => { const { title, text, basis } = override ?? stopInfo[index].caption; return { number: index + 1, of: chapters.length, title, text, basis }; };

  function terminalShot(hold, { aspect = 16 / 9, insets, reducedMotion }) {
    const fov = aspect < 1 ? 60 : 42, half = Math.tan(fov * Math.PI / 360), [cx, cy, cz] = [24, 2, 0], halfWidth = 24, bottom = insets?.bottom ?? (aspect < 1 ? 0.3 : 0.24);
    const yaw = 0.42, pitch = -0.2, distance = Math.max(halfWidth / (half * aspect), 17 / half) * 0.98;
    const eye = [cx + distance * Math.sin(yaw) * Math.cos(pitch), cy - distance * Math.sin(pitch) - bottom * distance * half * 0.7, cz + distance * Math.cos(yaw) * Math.cos(pitch)];
    const seconds = hold * chapterOf.terminal.hold, left = (1 - hold) * chapterOf.terminal.hold;
    return { eye, yaw, pitch, fov, near: 0.5, far: 60000, veil: reducedMotion ? 0 : clamp01(1 - Math.min(seconds, left) / VEIL_SECONDS), held: false, shuttle: null };
  }
  // The close view rides behind the last setter on that setter's own clear path, from the worksite to the last fixture; a cut brings the visitor back.
  const RIDE = { behind_m: 4.6, ahead_m: { wide: 1.2, narrow: 0.6 }, fov: { wide: 56, narrow: 68 }, from: 0.41, turned: 0.47, inside: 0.61, last: 0.84, cut: 0.88 }, followedSetter = setters.at(-1);
  const ridePath = [worksite.position, followedSetter.enter[1], ...followedSetter.enter.slice(2), ...followedSetter.corridor.slice(1)];
  const rideAt = new THREE.CatmullRomCurve3(ridePath, false, 'centripetal'), rideLength = rideAt.getLength();
  const shareNear = point => {
    let nearest = 0, least = Infinity;
    for (let k = 0; k <= 200; k++) { const d = rideAt.getPointAt(k / 200).distanceToSquared(point); if (d < least) { least = d; nearest = k / 200; } }
    return nearest;
  };
  // The setter's way in, as shares of the ride: the camera keeps its distance behind the machine instead of running a clock of its own.
  const wayIn = lengthsOf(followedSetter.enter).reduce((all, l) => [...all, all.at(-1) + l], [0]), wayInShares = followedSetter.enter.map((point, i) => i ? shareNear(point) : 0);
  function setterShare(hold) {
    const inside = part(setterTime(part(hold, CARRY.installFrom, FITTED_BY), rowCount - 1), SETTER_TIMES.load, SETTER_TIMES.inside), gone = smooth(inside) * wayIn.at(-1);
    const next = Math.max(1, wayIn.findIndex(l => l >= gone));
    return mix(wayInShares[next - 1], wayInShares[next], part(gone, wayIn[next - 1], wayIn[next]));
  }
  const rideStops = [shareNear(followedSetter.corridor[0]), shareNear(followedSetter.corridor.at(-1))];
  function rideWithSetter(pose, hold, { reducedMotion, aspect = 16 / 9 }) {
    const shape = aspect < 1 ? 'narrow' : 'wide';
    const along = part(hold, RIDE.inside, RIDE.last);
    const behind = RIDE.behind_m / rideLength, start = Math.max(0, rideStops[0] - behind), end = rideStops[1] - behind;
    const share = along > 0 ? mix(start, end, along) : Math.min(start, Math.max(0, setterShare(hold) - behind));
    const still = reducedMotion ? (hold > RIDE.from ? mix(start, end, 0.4) : 0) : share;
    const veil = Math.max(pose.veil, reducedMotion ? 0 : clamp01(1 - Math.abs(hold - RIDE.cut) * chapterOf.installation.hold / VEIL_SECONDS));
    if (hold <= RIDE.from || hold >= RIDE.cut) return { ...pose, veil };
    const eye = rideAt.getPointAt(still), target = new THREE.Vector3(), away = reducedMotion ? 1 : smooth(part(hold, RIDE.from, RIDE.turned));
    for (const share of [0.7, 1, 1.3]) target.addScaledVector(rideAt.getPointAt(Math.min(1, still + behind * share)), 1 / 3);
    target.x += RIDE.ahead_m[shape];
    target.lerp(followedSetter.group.position, 1 - along);
    const look = target.sub(eye).normalize(), yaw = Math.atan2(-look.x, -look.z), pitch = Math.asin(look.y);
    const turned = Math.atan2(Math.sin(yaw - pose.yaw), Math.cos(yaw - pose.yaw));
    return { ...pose, veil, eye: eye.toArray(), yaw: pose.yaw + turned * away, pitch: mix(pose.pitch, pitch, away), fov: mix(pose.fov, RIDE.fov[shape], away) };
  }
  function viewpoint(at, view) {
    const { chapter: { stop }, travelling, travel, hold } = at;
    visit.group.visible = stop !== 'terminal';
    if (stop === 'terminal') return terminalShot(hold, view);
    const s = visitStops[stop];
    const pose = visit.seek(travelling ? mix(s.leave, s.start, travel) : mix(s.start, s.end, toVisitTime(stop, hold)), view);
    const fitted = inspection.state().complete;
    return stop === 'installation' && !travelling && fitted ? rideWithSetter(pose, hold, view) : pose;
  }

  let state = null;
  function seek(progress, { scenario = 'pass', aspect, reducedMotion = false, insets } = {}) {
    if (!SCENARIOS[scenario]) throw new RangeError(`unknown inspection scenario: ${scenario}`);
    const at = where(progress), { chapter } = at, { place, stage } = stopInfo[chapter.index], atYard = place === 'yard';
    const cargo = freightProgress(at), leg = freight.seek(cargo).leg;
    const sceneName = atYard ? 'yard' : leg;
    ship.visible = atYard && shipWas.visible;
    yard.visible = atYard;
    if (cargo >= 1) freight.group.getObjectByName('tug').visible = false;
    moon.visible = atYard || place === 'harbor';
    lightFor(sceneName, chapter.stop);

    const scan = inspection.seek(clamp01((at.p - chapterOf.inspection.start) / (chapterOf.inspection.to - chapterOf.inspection.start)), { scenario });
    const wantsInstall = at.p > chapterOf.installation.from, held = wantsInstall && !scan.complete;
    const { installation, airlock: last } = chapterOf;
    const approachK = part(at.p, installation.from, installation.start), holdK = part(at.p, installation.start, installation.to);
    const join = HANDLING.release.to * part(at.p, chapterOf.handling.start, chapterOf.handling.to);
    let carry = join, fitting = 0, feeding = 0;
    if (wantsInstall && scan.complete) {
      feeding = smooth(part(approachK, 0, 0.25));
      carry = holdK > 0 ? mix(HANDLING.lift.to, 1, part(holdK, 0, CARRY.installFrom)) : mix(HANDLING.reach.from, HANDLING.lift.to, part(approachK, 0.25, 1));
      fitting = part(holdK, CARRY.installFrom, FITTED_BY);
    }
    pallet.position.x += feeding * feed;
    const handled = handling.seek(carry, { inspection: scan.complete ? 'pass' : 'unchecked' });
    fabrication.seek(part(at.p, chapterOf.berth.from, chapterOf.fabrication.to));

    const flying = part(at.p, chapterOf.inspection.from, chapterOf.inspection.start), onWay = smooth(part(flying, 0.02, 0.9));
    courier.position.copy(flight.getPointAt(flying < 0.9 ? onWay : 1));
    courier.position.y += courier.userData.grip_m + smooth(part(flying, 0.94, 1)) * 2.5;
    const leaving = part(at.p, chapterOf.inspection.start, chapterOf.inspection.start + 0.25 * (chapterOf.inspection.to - chapterOf.inspection.start));
    courier.position.y += leaving * 22;
    courier.position.x -= smooth(leaving) * 30;
    courier.visible = leaving < 1;

    seatAll();
    if (flying < 0.92) gives(inFlight, plainMaterials);
    else if (carry < HANDLING.lift.from || !scan.complete) gives(onPallet, scan.complete || flying < 1 ? plainMaterials : scannedMaterials);
    else gives(onCarrier, plainMaterials);
    setters.forEach((setter, i) => { setter.group.visible = fitting > 0 || at.p > installation.from; setter.group.position.copy(setter.wait); });
    const placed = fitting > 0 ? placeFixtures(fitting) : 0;
    const installed = placed === count && fitting >= 1;
    set.visible = !installed;
    followed.forEach(mesh => { mesh.visible = installed; });
    setters.forEach(setter => { if (at.p > last.start) setter.group.visible = false; });
    reachRods.visible = fitting > 0 && fitting < 1;

    frame.seek(installed ? 0.9 + 0.1 * part(at.p, last.from, last.start + 0.6 * (last.to - last.start)) : 0.5, { outline: false });
    const pose = viewpoint(at, { aspect, reducedMotion, insets });
    sky.position.set(...pose.eye);
    cabinWindow.visible = chapter.stop === 'lift';
    if (cabinWindow.visible) frameWindow(pose, aspect);
    const captionIndex = at.travelling && at.travel < 0.5 && !reducedMotion ? chapter.index - 1 : chapter.index;
    state = {
      progress: at.p, stop: chapter.stop, index: chapter.index, place, stage, travelling: at.travelling, scenario, held,
      caption: captionFor(captionIndex, held && captionIndex === installation.index ? HELD_CAPTIONS[scenario] : null),
      camera: { eye: pose.eye, yaw: pose.yaw, pitch: pose.pitch, fov: pose.fov, near: pose.near, far: Math.max(pose.far, 24000) }, veil: pose.veil,
      inspection: { active: chapter.stop === 'inspection' && !at.travelling, phase: scan.phase, title: scan.title, text: scan.text, result: scan.inspection, released: scan.released, complete: scan.complete, records: scan.records },
      set: { lot: LOT, component, holder: installed ? 'ship' : fitting > 0 ? 'setters' : tray.parent === courier ? 'courier' : tray.parent === onPallet.parent ? 'pallet' : handled.heldBy.join('+'), placed, count },
      installed, complete: installed && at.p === 1,
    };
    return state;
  }

  function apply(camera) {
    const { eye, yaw, pitch, fov, near, far } = state.camera;
    camera.position.set(...eye);
    camera.rotation.set(pitch, yaw, 0, 'YXZ');
    Object.assign(camera, { fov, near, far });
    camera.updateProjectionMatrix();
  }

  // Ship parts smaller than a pixel or so are left out of a distant view; layers keep this apart from the host's own `visible`.
  const shipParts = [];
  ship.traverse(o => {
    if (!o.isMesh || followed.includes(o)) return;
    const b = new THREE.Box3().setFromObject(o);
    if (!b.isEmpty()) shipParts.push({ mesh: o, mask: o.layers.mask, centre: b.getCenter(new THREE.Vector3()), radius: b.getSize(new THREE.Vector3()).length() / 2 });
  });
  function trim(camera, viewportHeight, smallest_px = 2.5) {
    if (!ship.visible) return { kept: 0, of: shipParts.length };
    const perRadian = viewportHeight / (2 * Math.tan(camera.fov * Math.PI / 360));
    let kept = 0;
    for (const { mesh, mask, centre, radius } of shipParts) {
      const size_px = 2 * radius * perRadian / Math.max(0.1, centre.distanceTo(camera.position) - radius);
      mesh.layers.mask = size_px < smallest_px ? 0 : mask;
      if (mesh.layers.mask) kept++;
    }
    return { kept, of: shipParts.length };
  }

  function dispose() {
    for (const { mesh, mask } of shipParts) mesh.layers.mask = mask;
    ship.visible = shipWas.visible;
    for (const { mesh, visible, material } of shipWas.followed) Object.assign(mesh, { visible, material });
    gives(onPallet, scannedMaterials);
    inspection.dispose();
    handling.dispose();
    for (const module of [frame, freight, fabrication, visit]) module.dispose();
    for (const resource of owned) resource.dispose();
    owned.clear();
    group.removeFromParent();
    group.clear();
  }

  seek(0);
  return {
    group, seek, apply, trim, dispose, advance, changeScenario, durationOf, state: () => state, slots,
    stops: chapters.map((c, i) => ({ id: c.stop, place: stopInfo[i].place, stage: stopInfo[i].stage, start: c.start, end: c.to, at: c.stop === 'inspection' ? c.start : c.to - 1e-6, caption: captionFor(i) })),
    look: { exposure: 1, environmentIntensity: 0.16, background: 0x05070b },
  };
}
