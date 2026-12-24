import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { createYardFabrication, OPERATIONS, SUGGESTED_BOUNDS, MINIMUM_SIZE_M } from './yard-fabrication.js';

const LONG_BOUNDS = { min: [40, -6, 10], max: [78, 3, 24] };
const TIGHT_BOUNDS = { min: [0, 0, 0], max: MINIMUM_SIZE_M };
const SAMPLES = 2600;
const FASTEST_MPS = 5;
const canvas = document.getElementById('view');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, logarithmicDepthBuffer: true });
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.setClearColor(0x07090c);
renderer.shadowMap.enabled = true;
const scene = new THREE.Scene();
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.35;
scene.add(new THREE.HemisphereLight(0xb8c4d0, 0x1a1d22, 0.9));
const sun = new THREE.DirectionalLight(0xfff4e6, 2.2);
sun.position.set(8, 16, 11);
sun.castShadow = true;
Object.assign(sun.shadow.camera, { left: -15, right: 15, top: 10, bottom: -10, far: 50 });
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.bias = -0.0005;
const fill = new THREE.DirectionalLight(0x8aa4c0, 0.5);
fill.position.set(-7, -3, -6);
scene.add(sun, fill);
const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 500);
const cell = createYardFabrication(THREE);
scene.add(cell.group);

const gap = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]));
const snapshot = c => { const p = []; c.group.updateMatrixWorld(true); c.group.traverse(o => { p.push(...o.matrixWorld.elements, +o.visible, o.geometry?.drawRange.count === Infinity ? -1 : o.geometry?.drawRange.count ?? 0); if (o.name === 'coated-panel') p.push(...o.geometry.attributes.color.array); }); return JSON.stringify(p); };
const boundsOf = c => { c.group.updateMatrixWorld(true); const box = new THREE.Box3(); c.group.traverse(o => { if (o.isMesh && o.visible) box.expandByObject(o, true); }); return box; };

function motion(c, record, name) {
  let contactError = 0, minGap = Infinity, sampleJump = 0, toolJump = 0, before = null, monotone = true, worked = {}, lifts = {}, liftHeight = 0;
  for (let i = 0; i <= SAMPLES; i++) {
    c.seek(i / SAMPLES);
    const s = c.inspect();
    if (s.surface) { const d = gap(s.tip, s.surface); contactError = Math.max(contactError, d); if (s.working) worked[s.tool] = (worked[s.tool] || 0) + 1; }
    minGap = Math.min(minGap, s.gantry_gap_m);
    if (before) {
      for (const { id } of OPERATIONS) {
        sampleJump = Math.max(sampleJump, gap(s.samples[id], before.samples[id]));
        toolJump = Math.max(toolJump, gap(s.tools[id], before.tools[id]));
        monotone &&= s.laid_m[id] >= before.laid_m[id] - 1e-9;
      }
      monotone &&= s.coated >= before.coated - 1e-9;
      if (before.working && !s.working) lifts[before.tool] = (lifts[before.tool] || 0) + 1;
    }
    before = s;
  }
  record(`${name}: the tool follows its surface point while it works and hops`, contactError < 1e-3 && OPERATIONS.every(o => worked[o.id] > 100), { contactError, worked });
  record(`${name}: every tool lifts off between strokes`, OPERATIONS.every(o => lifts[o.id] >= 10), lifts);
  const step_s = c.duration_s / SAMPLES;
  record(`${name}: samples and tools never jump`, sampleJump / step_s < FASTEST_MPS && toolJump / step_s < FASTEST_MPS, { sample_mps: sampleJump / step_s, tool_mps: toolJump / step_s });
  record(`${name}: the two gantries keep clear of each other`, minGap > 0.25, { minGap });
  record(`${name}: material only accumulates going forward`, monotone);
}

window.runChecks = () => {
  const results = [], record = (check, ok, detail = {}) => results.push({ check, ok: !!ok, ...detail });
  for (const [name, bounds] of [['suggested bounds', SUGGESTED_BOUNDS], ['tight bounds', TIGHT_BOUNDS], ['long bounds', LONG_BOUNDS]]) {
    const c = name === 'suggested bounds' ? cell : createYardFabrication(THREE, { bounds });
    motion(c, record, name);
    let outside = 0;
    const room = new THREE.Box3(new THREE.Vector3(...bounds.min), new THREE.Vector3(...bounds.max)).expandByScalar(0.01);
    for (const p of [0, 0.1, 0.25, 0.4, 0.55, 0.7, 0.85, 1]) { c.seek(p); if (!room.containsBox(boundsOf(c))) outside++; }
    record(`${name}: stays inside the supplied bounds`, !outside, { outside, box: boundsOf(c) });
    if (c !== cell) c.dispose();
  }
  const stops = [0, 0.13, 0.31, ...cell.milestones.map(m => m.progress), 0.66, 0.9, 1];
  const forward = stops.map(p => { cell.seek(p); return snapshot(cell); });
  for (const p of [...stops].reverse()) { cell.seek(1 - p); cell.seek(p); }
  const back = [...stops].reverse().map(p => { cell.seek(p); return snapshot(cell); }).reverse();
  record('rewind reproduces every frame exactly', forward.every((f, i) => f === back[i]), { stops: stops.length });
  const inside = cell.milestones.map(m => { cell.seek(m.progress); const s = cell.inspect(); return { id: m.id, working: s.working, laid: s.laid_m }; });
  cell.seek(1);
  const total = cell.inspect().laid_m;
  record('three distinct intermediate states, each part-way through its own operation', new Set(inside.map(s => JSON.stringify(s.laid))).size === 3 &&
    cell.milestones.every((m, i) => inside[i].working && inside[i].laid[m.operation] > 0.2 * total[m.operation] && inside[i].laid[m.operation] < 0.85 * total[m.operation]), { inside, total });
  record('one operation can be played on its own', OPERATIONS.every(({ id }) => { const a = cell.seek(0, { operation: id }), b = cell.seek(1, { operation: id }); return a.operation === id && b.operation === id && b.progress > a.progress; }));
  let refused = false;
  try { createYardFabrication(THREE, { bounds: { min: [0, 0, 0], max: [12, 6, 6] } }); } catch (e) { refused = e instanceof RangeError; }
  record('bounds that are too small are refused', refused);
  renderer.render(scene, camera);
  const held = renderer.info.memory.geometries;
  const extra = createYardFabrication(THREE);
  scene.add(extra.group);
  renderer.render(scene, camera);
  const more = renderer.info.memory.geometries;
  extra.dispose();
  renderer.render(scene, camera);
  record('dispose releases every geometry', more > held && renderer.info.memory.geometries === held && !extra.group.parent, { held, more, after: renderer.info.memory.geometries });
  return results;
};

window.show = (progress, view = 'cell', turn = null) => {
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  const { target, direction, radius_m } = cell.views[view], from = turn ? new THREE.Vector3(...turn).normalize() : direction;
  const d = radius_m / Math.sin(camera.fov * Math.PI / 360) / Math.max(0.5, Math.min(1, camera.aspect));
  camera.position.copy(target).addScaledVector(from, d);
  camera.lookAt(target);
  camera.updateProjectionMatrix();
  const status = cell.seek(progress), t0 = performance.now();
  for (let i = 0; i < 200; i++) cell.seek(progress + (i % 2 ? 1e-4 : 0));
  const seek_ms = (performance.now() - t0) / 200;
  cell.seek(progress);
  renderer.shadowMap.enabled = false;
  renderer.render(scene, camera);
  const calls = renderer.info.render.calls, triangles = renderer.info.render.triangles;
  renderer.shadowMap.enabled = true;
  renderer.render(scene, camera);
  return { ...status, calls, triangles, seek_ms: +seek_ms.toFixed(3) };
};
window.milestones = cell.milestones;
window.duration = cell.duration_s;
window.ready = true;
