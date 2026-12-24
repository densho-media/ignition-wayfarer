// Isolated checks of web/engineering/yard-visit.js (#178), run by tests/test_yard_visit.py: node check.mjs
import assert from 'node:assert/strict';
import { createYardVisit, project, segmentMeets, usableFrame, SHUTTLE } from '../../web/engineering/yard-visit.js';
import { SAMPLES } from './sample.mjs';

class Node3 {
  constructor() { this.up = { set() {} }; this.children = []; this.position = { set: (...p) => { this.at = p; } }; this.rotation = { set: (...r) => { this.turned = r; } }; }
  lookAt() {} add(...o) { this.children.push(...o); }
  traverse(f) { f(this); this.children.forEach(c => c.traverse(f)); }
  removeFromParent() {} clear() { this.children = []; }
}
const live = new Set();
class Resource { constructor() { live.add(this); } rotateZ() { return this; } dispose() { live.delete(this); } }
const STUB = { Group: Node3, Mesh: class extends Node3 { constructor(g, m) { super(); this.geometry = g; this.material = m; } },
  MeshStandardMaterial: Resource, CylinderGeometry: Resource, BoxGeometry: Resource, CapsuleGeometry: Resource, SphereGeometry: Resource };

const ASPECTS = { portrait: 390 / 844, narrow: 320 / 700, tablet: 3 / 4, landscape: 844 / 390, tallCaption: 844 / 391, desktop: 16 / 9 };
const INSETS = { portrait: { top: 0.1, right: 0.05, bottom: 0.3, left: 0.05 }, landscape: { top: 0.08, right: 0.05, bottom: 0.24, left: 0.05 } };
const TALL_CAPTION = { top: 0.06, right: 0.05, bottom: 0.45, left: 0.05 };
const insetsAt = aspect => aspect === ASPECTS.tallCaption ? TALL_CAPTION : aspect < 1 ? INSETS.portrait : INSETS.landscape;
const TRACE_STAGES = ['surface', 'lift', 'freight', 'harbor', 'yard', 'qa', 'install', 'proving', 'service'];
const ROUTE_STEPS = 4000, RETURN_STEPS = 1000, EPS = 1e-6, NEAR_MIDDLE = 0.75;
const steps = n => Array.from({ length: n + 1 }, (_, i) => i / n);
const corners = b => [0, 1, 2, 3, 4, 5, 6, 7].map(i => [i & 1 ? b.max[0] : b.min[0], i & 2 ? b.max[1] : b.min[1], i & 4 ? b.max[2] : b.min[2]]);
const distance = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]));
const inFrame = (pose, aspect, points, name) => {
  const f = usableFrame(insetsAt(aspect));
  for (const p of points) {
    const q = project(pose, aspect, p);
    assert.ok(q.depth > pose.near && q.depth < pose.far, `${name}: a corner is outside the depth range`);
    assert.ok(q.x >= f.left - EPS && q.x <= f.right + EPS && q.y >= f.bottom - EPS && q.y <= f.top + EPS, `${name}: ${q.x.toFixed(2)}, ${q.y.toFixed(2)} leaves the usable frame`);
  }
};
const shuttlePoints = s => [0, SHUTTLE.length_m].map(k => s.position.map((v, i) => v + s.outward[i] * k));

function checkPath(name, at, places, STEPS) {
  let last = null, widest = 0;
  for (let i = 0; i <= STEPS; i++) {
    const pose = at(i / STEPS), volumes = places[pose.place].volumes || [];
    assert.ok([...pose.eye, pose.yaw, pose.pitch, pose.fov, pose.near, pose.far].every(Number.isFinite), `${name}: a pose is not a number at ${i / STEPS}`);
    for (const v of volumes) {
      assert.ok(!segmentMeets(pose.eye, pose.eye, v, 1), `${name}: the camera is inside ${v.id} at ${i / STEPS} (${pose.stop})`);
      if (pose.shuttle) { const [a, b] = shuttlePoints(pose.shuttle); assert.ok(!segmentMeets(a, b, v, 1), `${name}: the shuttle meets ${v.id} at ${i / STEPS}`); }
    }
    if (pose.shuttle) {
      const [a, b] = shuttlePoints(pose.shuttle), box = { min: a.map((v, k) => Math.min(v, b[k])), max: a.map((v, k) => Math.max(v, b[k])) };
      assert.ok(!segmentMeets(pose.eye, pose.eye, box, SHUTTLE.radius_m + 1), `${name}: the camera is inside the shuttle at ${i / STEPS}`);
    }
    if (last && last.place === pose.place && pose.place !== 'lift') {
      if (pose.place !== 'surface') for (const v of volumes) assert.ok(!segmentMeets(last.eye, pose.eye, v, 1), `${name}: the camera crosses ${v.id}`);
      const span = Math.max(...Object.values(places[pose.place]).filter(b => b?.min).map(b => distance(b.min, b.max)), 60);
      widest = Math.max(widest, distance(last.eye, pose.eye) / span);
    }
    if (last && last.place !== pose.place) assert.ok(last.veil > 0.95 && pose.veil > 0.95, `${name}: the cut ${last.place} to ${pose.place} shows (${last.veil}, ${pose.veil})`);
    last = pose;
  }
  assert.ok(widest * STEPS < 240, `${name}: the camera jumps by ${widest.toFixed(3)} of the place in one step`);
}

for (const [sample, places] of Object.entries(SAMPLES)) {
  const visit = createYardVisit(STUB, places), yard = places.yard;
  assert.deepEqual(visit.stops.map(s => s.place).filter((p, i, a) => p !== a[i - 1]), ['surface', 'lift', 'harbor', 'yard']);
  for (const [device, aspect] of Object.entries(ASPECTS)) {
    const name = `${sample} ${device}`, view = { aspect, insets: insetsAt(aspect) }, still = { ...view, reducedMotion: true }, at = id => visit.seek(visit.stops.find(s => s.id === id).at, view);
    checkPath(name, p => visit.seek(p, view), places, ROUTE_STEPS);

    for (const s of visit.stops) assert.ok(visit.seek(s.at, view).veil < 1e-6 && !visit.seek(s.at, view).moving, `${name}: the stop ${s.id} is covered`);
    inFrame(at('reveal'), aspect, corners(yard.envelope), `${name} reveal`);
    for (const id of ['fabrication', 'handling', 'inspection']) inFrame(at(id), aspect, corners(yard[id]), `${name} ${id}`);
    const bay = yard.installation, middle = bay.min.map((v, i) => (v + bay.max[i]) / 2), site = at('installation');
    inFrame(site, aspect, [middle], `${name} installation`);
    for (const id of ['fabrication', 'handling', 'inspection']) assert.ok(!segmentMeets(site.eye, middle, yard[id]), `${name}: ${id} hides the installation bay`);
    if (sample === 'wayfarer') assert.ok(!site.held && distance(site.eye, middle) < 25, `${name}: the installation bay is seen from ${distance(site.eye, middle).toFixed(0)} m`);
    inFrame(at('airlock'), aspect, [yard.airlock.position], `${name} airlock`);
    inFrame(at('harbor'), aspect, corners(places.harbor.transfer), `${name} harbor`);
    for (const id of ['departure', 'berth']) for (const k of [0, 0.5, 1]) {
      const s = visit.stops.find(x => x.id === id), pose = visit.seek(s.start + (s.at - s.start) * k + EPS * (1 - k), view);
      if (id === 'departure' || k === 1) inFrame(pose, aspect, shuttlePoints(pose.shuttle), `${name} ${id} shuttle at ${k}`);
    }
    const alongShip = steps(20).flatMap(x => steps(4).flatMap(y => steps(4).map(z => [x, y, z].map((k, i) => yard.ship.min[i] + k * (yard.ship.max[i] - yard.ship.min[i])))));
    for (const p of steps(ROUTE_STEPS)) {
      const pose = visit.seek(p, view);
      if (pose.place !== 'yard' || !pose.moving) continue;
      const seen = [...alongShip, ...corners(yard.envelope)].map(point => project(pose, aspect, point));
      assert.ok(seen.some(q => q.depth > 0 && Math.abs(q.x) < NEAR_MIDDLE && Math.abs(q.y) < NEAR_MIDDLE), `${name}: the way to ${pose.stop} looks past the yard at ${p}`);
    }
    const approach = visit.stops.find(s => s.id === 'approach');
    for (const k of [0.01, 0.5, 1]) {
      const pose = visit.seek(approach.start + (approach.at - approach.start) * k, view);
      inFrame(pose, aspect, shuttlePoints(pose.shuttle), `${name} approach shuttle at ${k}`);
    }
    for (const k of [0, 0.4, 0.8, 1]) inFrame(visit.seek(visit.stops[0].at * k, view), aspect, [places.surface.climber(visit.seek(visit.stops[0].at * k, view).local)], `${name} climber at ${k}`);
    for (const b of yard.solids || []) assert.ok(!segmentMeets(at('airlock').eye, yard.airlock.position, b), `${name}: the ship hides its airlock`);

    for (const p of [0.97, 0.03, 0.5, 0.31, 0.72]) {
      const once = visit.seek(p, view); visit.seek(1 - p, still); visit.seek(p / 2, { aspect: 1 });
      assert.deepEqual(visit.seek(p, view), once, `${name}: seeking back to ${p} differs`);
    }
    const seen = new Set();
    for (let i = 0; i <= 1000; i++) { const s = visit.seek(i / 1000, still); assert.equal(s.veil, 0); assert.equal(s.moving, false); seen.add(JSON.stringify([s.eye, s.yaw, s.pitch])); }
    assert.equal(seen.size, visit.stops.length, `${name}: reduced motion shows ${seen.size} still views`);

    for (const s of visit.stops) for (const p of [s.start + EPS, s.at, (s.start + s.at) / 2, Math.max(0, s.start - 0.01)]) {
      const back = visit.returnFrom(p), from = visit.seek(p, view), end = back.seek(1, view);
      checkPath(`${name} return from ${s.id}`, t => back.seek(t, view), places, RETURN_STEPS);
      if (from.index >= visit.stops.findIndex(x => x.id === 'berth')) assert.ok(distance(back.seek(0, view).eye, from.eye) < 1e-6, `${name}: the return from ${s.id} starts elsewhere`);
      assert.equal(end.place, 'harbor'); assert.equal(end.veil, 0);
      assert.ok(distance(end.shuttle.position, places.harbor.dock.position) < 1e-6);
    }
  }
  const order = visit.stops.map(s => TRACE_STAGES.indexOf(s.stage));
  assert.ok(order.every((v, i) => v >= 0 && (!i || v >= order[i - 1])), `the trace stages step back along the route: ${visit.stops.map(s => s.stage)}`);
  let p = -1; const walked = [];
  for (const s of visit.stops) { p = visit.next(p); walked.push(visit.seek(p).stop); assert.equal(p, s.at); }
  assert.deepEqual(walked, visit.stops.map(s => s.id));
  for (const s of [...visit.stops].reverse().slice(1)) { p = visit.previous(p); assert.equal(p, s.at); }
  assert.equal(visit.previous(p), visit.stops[0].at);
  for (const s of visit.stops) assert.ok(s.caption.text.length <= 230 && s.caption.basis, `${s.id}: the caption is long or has no basis`);
  visit.dispose();
  assert.equal(live.size, 0, 'the shuttle leaves GPU resources behind');
}

const at = (sample, id) => { const v = createYardVisit(STUB, SAMPLES[sample]); return v.seek(v.stops.find(s => s.id === id).at); };
assert.equal(at('wayfarer', 'airlock').held, false, 'a free airlock is seen close by');
assert.equal(at('crowded', 'airlock').held, true, 'a crane over the airlock keeps the camera outside');
const eyed = createYardVisit(STUB, { ...SAMPLES.wayfarer, yard: { ...SAMPLES.wayfarer.yard, worksite: { position: [163, 20, -14], direction: [1, 0, 0] } } });
assert.deepEqual(eyed.seek(eyed.stops.find(s => s.id === 'installation').at).eye, [163, 20, -14], 'a supplied worksite is where the camera goes');
const blocked = structuredClone({ ...SAMPLES.wayfarer.yard, volumes: [{ id: 'crane', min: [20, 10, 80], max: [60, 50, 95] }] });
assert.throws(() => createYardVisit(STUB, { ...SAMPLES.wayfarer, yard: blocked }).seek(0), /yard.berth/, 'a crane in front of the berth is refused');
assert.throws(() => createYardVisit(STUB, { ...SAMPLES.wayfarer, lift: {} }), /lift.window/);
console.log('yard visit: PASS');
