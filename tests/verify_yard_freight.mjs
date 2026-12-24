import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { readFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [vendorSite, shotsDir] = process.argv.slice(2);
const modulePath = resolve('web/engineering/yard-freight.js');
const THREE = await import(pathToFileURL(join(vendorSite, 'vendor/three/three.module.min.js')));
const { createFreight, freightPlan } = await import(pathToFileURL(modulePath));

const STEPS = 6000, SAME_POINT_M = 1e-6, LARGEST_LOADED_STEP_M = 1.6;
const distance = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]));
const passed = [];
const check = (name, run) => { run(); passed.push(name); console.log('PASS', name); };
const visibleParts = freight => {
  freight.group.updateMatrixWorld(true);
  const parts = {};
  freight.group.traverseVisible(o => { parts[o.id] = [...o.matrixWorld.elements]; });
  return JSON.stringify(parts);
};
const shownTracks = (freight, name) => {
  const found = [];
  freight.group.traverseVisible(o => { if (o.name === name) found.push(o); });
  return found;
};

const plan = freightPlan();

check('every handoff happens where both holders carry the cargo', () => {
  assert.deepEqual(plan.handoffs.map(h => [h.leg, h.cargo, h.from, h.to].join(' ')), [
    'surface lot cart climber', 'terminal lot climber arm', 'terminal lot arm freighter', 'harbor lot freighter lotArm', 'harbor lot lotArm tug',
    'harbor module importer moduleArm', 'harbor module moduleArm tug', 'yard lot tug arm', 'yard lot arm lotRack', 'yard module tug arm', 'yard module arm moduleRack']);
  for (const h of plan.handoffs) assert.ok(distance(h.given, h.taken) < SAME_POINT_M, JSON.stringify(h));
});

check('a scene ends with the holder the next scene starts with', () => {
  for (const leg of plan.legs.slice(1)) {
    const before = plan.at(leg.from - 1e-9), after = plan.at(leg.from);
    assert.equal(after.leg, leg.id);
    for (const cargo of ['lot', 'module']) if (before.cargo[cargo]) {
      assert.equal(before.cargo[cargo].holder, after.cargo[cargo].holder);
      const seat = p => p.cargo[cargo].position.map((v, i) => v - p.movers[p.cargo[cargo].holder][i]);
      assert.ok(distance(seat(before), seat(after)) < SAME_POINT_M);
    }
  }
});

check('cargo in hand moves without a jump inside a scene', () => {
  let worst = 0;
  for (let i = 1; i <= STEPS; i++) {
    const a = plan.at((i - 1) / STEPS), b = plan.at(i / STEPS);
    if (a.leg !== b.leg) continue;
    for (const cargo of ['lot', 'module']) if (a.cargo[cargo]) {
      const step = distance(a.cargo[cargo].position, b.cargo[cargo].position);
      worst = Math.max(worst, step);
      assert.ok(step < LARGEST_LOADED_STEP_M, `${cargo} ${step} m at ${i / STEPS}`);
    }
  }
  console.log('     largest step', worst.toFixed(3), 'm of', STEPS);
});

const freight = createFreight(THREE);
check('one lot throughout; the module joins at the harbor by its own ship', () => {
  for (let i = 0; i <= 400; i++) {
    const pose = freight.seek(i / 400);
    assert.equal(shownTracks(freight, 'tracked_lot').length, 1);
    const module = shownTracks(freight, 'imported_module').length;
    assert.equal(module, pose.leg === 'harbor' || pose.leg === 'yard' ? 1 : 0);
  }
  assert.equal(plan.at(0.48).cargo.module.holder, 'importer');
});

check('the tether exists only at Luna Lift', () => {
  for (const leg of freight.legs) {
    freight.seek((leg.from + leg.to) / 2);
    assert.equal(shownTracks(freight, 'tether').length, leg.id === 'surface' || leg.id === 'terminal' ? 1 : 0, leg.id);
  }
});

check('reverse and shuffled seeks give the forward pictures', () => {
  const marks = Array.from({ length: 81 }, (_, i) => i / 80);
  const forward = marks.map(p => { freight.seek(p); return visibleParts(freight); });
  const orders = [marks.map((_, i) => 80 - i), marks.map((_, i) => (i * 37) % 81)];
  for (const order of orders) for (const i of order) { freight.seek(marks[i]); assert.ok(visibleParts(freight) === forward[i], 'at ' + marks[i]); }
});

check('end poses: cargo on its racks, tug empty, progress clamped', () => {
  const end = freight.seek(1);
  assert.equal(end.cargo.lot.holder, 'lotRack');
  assert.equal(end.cargo.module.holder, 'moduleRack');
  assert.deepEqual(end.cargo.lot.position, plan.receive.lot);
  assert.deepEqual(end.cargo.module.position, plan.receive.module);
  const last = visibleParts(freight);
  freight.seek(7);
  assert.ok(visibleParts(freight) === last);
  assert.equal(freight.seek(-3).cargo.lot.holder, 'cart');
});

check('a supplied berth and racks receive the cargo in the yard frame', () => {
  const placed = createFreight(THREE, { yard: { berth: { position: [40, 12, -300], approach: [0, 0, -1], up: [0, 1, 0] }, receive: { lot: [-6, 1, -11], module: [-6, 1, 12] }, drawStandIn: false } });
  placed.seek(1);
  const lot = placed.anchor('lot').toArray(), module = placed.anchor('module').toArray();
  const inWorld = ([x, y, z]) => { const side = new THREE.Vector3(0, 0, -1).cross(new THREE.Vector3(0, 1, 0)); return [40 + side.x * z, 12 + y, -300 - x]; };
  assert.ok(distance(lot, inWorld([-6, 1, -11])) < 1e-6, String(lot));
  assert.ok(distance(module, inWorld([-6, 1, 12])) < 1e-6, String(module));
  assert.throws(() => { const far = createFreight(THREE, { yard: { receive: { lot: [-60, 0, 0] } } }); for (let i = 0; i <= 200; i++) far.seek(i / 200); }, RangeError);
  placed.dispose();
});

function partsTouching(freight, mover, box, skip) {
  const hits = new Set(), inverse = new THREE.Matrix4(), matrix = new THREE.Matrix4(), point = new THREE.Vector3(), partBox = new THREE.Box3();
  inverse.copy(mover.matrixWorld).invert();
  freight.group.traverseVisible(o => {
    if (!o.isInstancedMesh || ['vault', 'ring', 'hoop', 'bell'].includes(o.userData.shape)) return;
    let owner = o;
    for (let n = o; n; n = n.parent) { if (skip.has(n) || n.userData.backdrop) return; if (n.parent === freight.group || n.parent?.parent === freight.group) owner = n.parent === freight.group && owner !== o ? owner : n; }
    for (let i = 0; i < o.count; i++) {
      o.getMatrixAt(i, matrix);
      matrix.premultiply(o.matrixWorld).premultiply(inverse);
      const e = matrix.elements, length = Math.hypot(e[4], e[5], e[6]), slender = o.userData.shape === 'strut' || (o.userData.shape === 'drum' && Math.hypot(e[0], e[1], e[2]) < 1);
      if (slender) {
        const n = Math.max(2, Math.min(80, Math.ceil(length / 0.3)));
        for (let k = 0; k <= n; k++) if (box.containsPoint(point.set(0, k / n - 0.5, 0).applyMatrix4(matrix))) { hits.add(owner.name + '/' + o.name); break; }
      } else if (partBox.copy(o.geometry.boundingBox || (o.geometry.computeBoundingBox(), o.geometry.boundingBox)).applyMatrix4(matrix).intersectsBox(box)) hits.add(owner.name + '/' + o.name);
    }
  });
  return hits;
}

check('moving cargo clears every other part', () => {
  const boxes = { tracked_lot: [2.3, 2.3, 5.9], imported_module: [2.9, 3, 4.4] };
  const problems = new Map();
  for (let i = 0; i <= 1200; i++) {
    freight.seek(i / 1200);
    freight.group.updateMatrixWorld(true);
    for (const [name, size] of Object.entries(boxes)) {
      const [mover] = shownTracks(freight, name);
      if (!mover) continue;
      const box = new THREE.Box3().setFromCenterAndSize(new THREE.Vector3(), new THREE.Vector3(...size));
      for (const hit of partsTouching(freight, mover, box, new Set([mover]))) { const key = name + ' × ' + hit, seen = problems.get(key) || [i / 1200, 0]; seen[1] = i / 1200; problems.set(key, seen); }
    }
  }
  assert.equal(problems.size, 0, JSON.stringify([...problems], null, 1));
});

check('dispose releases every geometry and material once detached', () => {
  const host = new THREE.Scene(), extra = createFreight(THREE), alive = new Set();
  host.add(extra.group);
  extra.group.traverse(o => { if (o.isMesh) for (const r of [o.geometry, o.material]) if (!alive.has(r)) { alive.add(r); r.addEventListener('dispose', () => alive.delete(r)); } });
  assert.ok(alive.size > 10);
  extra.dispose();
  assert.equal(alive.size, 0);
  assert.equal(host.children.length, 0);
});

if (shotsDir) {
  const { chromium } = createRequire(import.meta.url)('playwright');
  const page = `<!doctype html><meta name=viewport content="width=device-width"><style>html,body{margin:0;height:100%;background:#07090c}canvas{display:block;width:100vw;height:100vh}</style><canvas id=c></canvas>
<script type=importmap>{"imports":{"three":"/vendor/three/three.module.min.js","three/addons/":"/vendor/three/addons/"}}</script>
<script type=module>
import * as THREE from 'three'; import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'; import { createFreight } from '/yard-freight.js';
const renderer = new THREE.WebGLRenderer({ canvas: c, antialias: true, logarithmicDepthBuffer: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(devicePixelRatio); renderer.setSize(innerWidth, innerHeight, false); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.setClearColor(0x07090c);
const scene = new THREE.Scene(); scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.35;
scene.add(new THREE.HemisphereLight(0xb8c4d0, 0x1a1d22, 0.9)); const sun = new THREE.DirectionalLight(0xfff4e6, 2.2); sun.position.set(.6, .8, .5); scene.add(sun);
const fill = new THREE.DirectionalLight(0x8aa4c0, .5); fill.position.set(-.7, -.3, -.6); scene.add(fill);
const camera = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, .1, 100000); const t0 = performance.now(); const freight = createFreight(THREE); const buildMs = performance.now() - t0; scene.add(freight.group);
window.shoot = (p, eye, target, follow) => { freight.seek(p, { follow }); const t = new THREE.Vector3(...target), e = new THREE.Vector3(...eye); if (camera.aspect < 1) e.sub(t).multiplyScalar(1.35).add(t); camera.position.copy(e); camera.lookAt(t); renderer.render(scene, camera); return { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, buildMs: Math.round(buildMs) }; };
</script>`;
  const server = createServer(async (request, response) => {
    if (request.url === '/') return response.setHeader('content-type', 'text/html').end(page);
    const file = request.url === '/yard-freight.js' ? modulePath : join(vendorSite, request.url);
    try { const body = await readFile(file); response.setHeader('content-type', 'text/javascript').end(body); } catch { response.writeHead(404).end(); }
  });
  await new Promise(done => server.listen(0, '127.0.0.1', done));
  const views = [
    ['1_surface_cart', 0.05, [26, 10, 40], [30, 8, 0]], ['2_surface_climber', 0.135, [44, 20, 40], [4, 13, 0]], ['3_surface_climb', 0.175, [34, 4, 34], [0, 46, 0]],
    ['4_terminal_arrive', 0.31, [44, 20, 46], [10, -4, 0]], ['5_terminal_transfer', 0.385, [34, 6, 34], [17, 1, 0]], ['6_terminal_depart', 0.46, [52, 6, 50], [34, -10, 0]],
    ['7_harbor_wide', 0.56, [66, 34, 48], [-6, 0, 0]], ['8_harbor_lot', 0.6, [34, 14, 18], [4, 2, -8]], ['9_harbor_module', 0.665, [36, 14, 34], [6, 3, 12]],
    ['10_yard_approach', 0.81, [44, 14, 34], [16, 0, 0]], ['11_yard_crane', 0.885, [28, 14, 14], [0, 2, -6]], ['12_yard_end', 1, [34, 20, 34], [0, 1, 0]],
  ];
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  for (const [device, viewport] of [['desktop', { width: 1280, height: 720 }], ['phone', { width: 390, height: 844 }]]) {
    const tab = await browser.newPage({ viewport, deviceScaleFactor: 1 });
    const errors = [];
    tab.on('pageerror', e => errors.push(e.message));
    tab.on('console', m => { if (m.type() === 'error' && !m.text().includes('404')) errors.push(m.text()); });
    await tab.goto(`http://127.0.0.1:${server.address().port}/`);
    await tab.waitForFunction(() => window.shoot);
    for (const [name, ...view] of views) {
      const cost = await tab.evaluate(v => window.shoot(...v), view);
      await tab.screenshot({ path: join(shotsDir, `${device}_${name}.png`) });
      console.log(device, name, JSON.stringify(cost));
    }
    assert.deepEqual(errors, []);
  }
  await browser.close();
  server.close();
}
console.log(`${passed.length} checks passed`);
process.exit(0);
