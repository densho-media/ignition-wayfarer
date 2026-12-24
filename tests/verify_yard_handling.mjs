// Isolated check of web/engineering/yard-handling.js in a browser (#176): node tests/verify_yard_handling.mjs [picture folder]
// Needs Playwright on NODE_PATH and the pinned three.js package, which tools/web_export.py fetches.
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const pictures = process.argv[2];
const vendor = mkdtempSync(join(tmpdir(), 'yard-handling-'));
execFileSync('python3', ['-c', 'import sys, pathlib; sys.path[:0] = ["tools", "src/wayfarer"]; import web_export; web_export.vendor_three(pathlib.Path(sys.argv[1]))', vendor], { cwd: root });

const page_html = `<!doctype html><meta name="viewport" content="width=device-width"><style>body{margin:0;background:#05070b}canvas{display:block}</style>
<script type="importmap">{"imports":{"three":"/vendor/three/three.module.min.js","three/addons/":"/vendor/three/addons/"}}</script>
<script type="module">
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { createYardHandling } from '/yard-handling.js';
const turned = (x, y, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z));
const at = (x, y, z, q = turned(0, 0, 0)) => ({ position: new THREE.Vector3(x, y, z), quaternion: q });
const LAYOUTS = {
  near: { size: [2.4, 1.4, 1.6], work: at(-5, 0, 0), cradle: at(1.6, -2, 1.5), receiver: at(7, -0.5, -2) },
  far: { size: [1.1, 0.9, 2.2], work: at(6, 1, 9, turned(0, 0.7, 0)), cradle: at(-9, -3, 4, turned(0, 0.5, 0)), receiver: at(12, 4, -6, turned(0.25, -0.9, 0.2)) },
};
function standIn(size) {
  const g = new THREE.Group(), mat = c => new THREE.MeshStandardMaterial({ color: c, roughness: 0.45, metalness: 0.3 });
  const body = new THREE.Mesh(new THREE.BoxGeometry(...size), mat(0x59a7c8)); g.add(body);
  const lens = new THREE.Mesh(new THREE.CylinderGeometry(size[1] * 0.28, size[1] * 0.28, 0.02, 32), mat(0x0c1118));
  lens.rotation.x = Math.PI / 2; lens.position.z = size[2] / 2; g.add(lens);
  g.name = 'STAND_IN'; g.position.set(3, 2, 1); return g;
}
function wallAt(receiver) {
  const wall = new THREE.Mesh(new THREE.BoxGeometry(4, 4, 0.2), new THREE.MeshStandardMaterial({ color: 0x4c5a6b, roughness: 0.7 }));
  wall.quaternion.copy(receiver.quaternion);
  wall.position.set(0, 0, -0.1).applyQuaternion(receiver.quaternion).add(receiver.position); return wall;
}
function build(name) {
  const layout = LAYOUTS[name], scene = new THREE.Scene(), payload = standIn(layout.size), wall = wallAt(layout.receiver);
  scene.add(payload, wall);
  const yard = createYardHandling(THREE, { ...layout, payload });
  scene.add(yard.group);
  return { scene, payload, wall, yard, layout };
}
window.T = { THREE, RoomEnvironment, LAYOUTS, build, createYardHandling, standIn };
</script>`;

const types = { js: 'text/javascript', html: 'text/html' };
const server = createServer((request, response) => {
  const path = normalize(request.url.split('?')[0]);
  const send = (body, type) => { response.writeHead(200, { 'content-type': types[type] }); response.end(body); };
  if (path === '/') return send(page_html, 'html');
  if (path === '/yard-handling.js') return send(readFileSync(join(root, 'web/engineering/yard-handling.js')), 'js');
  if (path.startsWith('/vendor/three/')) return send(readFileSync(join(vendor, path)), 'js');
  response.writeHead(404); response.end();
});
await new Promise(ready => server.listen(0, '127.0.0.1', ready));
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
const errors = [];
page.on('pageerror', e => errors.push(String(e)));
page.on('console', m => { if (m.type() === 'error' && !m.text().includes('favicon')) errors.push(m.text()); });
let failed = 0;
const report = (name, ok, detail = '') => { if (!ok) failed++; console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? `: ${detail}` : ''}`); };

try {
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await page.waitForFunction(() => window.T);
  for (const layout of ['near', 'far']) {
    const results = await page.evaluate(name => {
      const { THREE, build } = window.T, out = [];
      const { scene, payload, wall, yard, layout } = build(name);
      const say = (what, ok, detail) => out.push([what, ok, detail]);
      const named = n => { const found = []; scene.traverse(o => { if (o.name === n) found.push(o); }); return found; };
      const meshesOf = o => { const found = []; o.traverse(m => { if (m.isMesh && !m.isInstancedMesh) found.push(m); }); return found; };
      const obb = m => {
        m.geometry.boundingBox || m.geometry.computeBoundingBox();
        const b = m.geometry.boundingBox, e = m.matrixWorld.elements, axes = [0, 4, 8].map(i => new THREE.Vector3(e[i], e[i + 1], e[i + 2]));
        const half = b.getSize(new THREE.Vector3()).multiplyScalar(0.5).toArray().map((h, i) => h * axes[i].length());
        return { centre: b.getCenter(new THREE.Vector3()).applyMatrix4(m.matrixWorld), axes: axes.map(a => a.normalize()), half };
      };
      const overlap = (a, b) => {
        let least = Infinity; const d = b.centre.clone().sub(a.centre);
        const span = (o, n) => o.axes.reduce((s, x, i) => s + Math.abs(x.dot(n)) * o.half[i], 0);
        for (const n of [...a.axes, ...b.axes, ...a.axes.flatMap(x => b.axes.map(y => x.clone().cross(y)))]) {
          if (n.lengthSq() < 1e-6) continue;
          n.normalize(); least = Math.min(least, span(a, n) + span(b, n) - Math.abs(d.dot(n)));
        }
        return least;
      };
      const pass = { inspection: 'pass' }, N = 2000, where = new THREE.Vector3(), before = new THREE.Vector3(), turn = new THREE.Quaternion(), turnBefore = new THREE.Quaternion();
      const grip = named('CARRIER_GRIP')[0], station = named('YARD_HANDLING_STATION')[0], cradle = named('YARD_HANDLING_CRADLE')[0], receiver = named('YARD_HANDLING_RECEIVER')[0];
      const instanced = []; named('YARD_HANDLING_CARRIER')[0].traverse(o => { if (o.isInstancedMesh) instanced.push(o); });
      const read = () => { scene.updateMatrixWorld(true); return payload.children[0].getWorldPosition(where); };
      let jump = 0, spin = 0, unheld = [], copies = 0, worst = { depth: -Infinity }, stationHits = 0, dragged = 0, joinedBack = 0, last = null;
      const snapshots = [], look = () => { const m = []; scene.traverse(o => m.push(...o.matrixWorld.elements.map(v => +v.toFixed(6)), o.visible, o.geometry?.drawRange.start, o.geometry?.drawRange.count)); return JSON.stringify(m); };
      for (let i = 0; i <= N; i++) {
        const s = yard.seek(i / N, pass);
        read(); payload.getWorldQuaternion(turn);
        if (i) { jump = Math.max(jump, where.distanceTo(before)); spin = Math.max(spin, turn.angleTo(turnBefore)); }
        if (i && where.distanceTo(before) > 1e-9 && !(s.heldBy.length === 1 && s.heldBy[0] === 'carrier')) dragged++;
        before.copy(where); turnBefore.copy(turn);
        if (!s.heldBy.length) unheld.push(i / N);
        if (named('STAND_IN').length !== 1) copies++;
        if (last && (s.joined < last.joined || s.machined < last.machined || (s.machined > 0 && s.joined < 1))) joinedBack++;
        last = s;
        if (i % 97 === 0) snapshots.push([i / N, look()]);
        if (i % 5) continue;
        const cargo = [obb(payload.children[0])], hand = meshesOf(grip).map(obb), fixed = [...meshesOf(cradle), ...meshesOf(receiver), wall].map(obb);
        for (const [what, xs, ys] of [['module/fixtures', cargo, fixed], ['grip/fixtures', hand, fixed], ['grip/module', hand, cargo]])
          for (const x of xs) for (const y of ys) { const depth = overlap(x, y); if (depth > worst.depth) worst = { depth, what, at: i / N }; }
        const keep = new THREE.Box3().setFromObject(station);
        if ([payload, grip, ...named('CARRIER_MAST')].some(o => new THREE.Box3().setFromObject(o).intersectsBox(keep))) stationHits++;
        const cargoTop = new THREE.Box3().setFromObject(payload).max.y;
        if (instanced.some(o => new THREE.Box3().setFromObject(o).min.y < cargoTop)) stationHits++;
      }
      let finer = 0;
      for (let i = 0; i <= 8 * N; i++) { yard.seek(i / N / 8, pass); payload.children[0].updateWorldMatrix(true, false); payload.children[0].getWorldPosition(where); if (i) finer = Math.max(finer, where.distanceTo(before)); before.copy(where); }
      say('the module never jumps', finer < jump / 7 && spin < 0.08, 'eight times finer sampling cuts the largest step from ' + jump.toFixed(4) + ' m to ' + finer.toFixed(4) + ' m');
      say('it is always held, and moves only in the carrier alone', !unheld.length && !dragged, unheld.length + ' unheld, ' + dragged + ' dragged');
      say('one module exists at every step', copies === 0);
      say('nothing passes through anything', worst.depth < 0.002, 'deepest contact ' + (worst.depth * 1000).toFixed(2) + ' mm, ' + worst.what + ' at ' + worst.at);
      say('carrier and module stay clear of the station and the rails', stationHits === 0);
      say('the seam is joined first, then machined', joinedBack === 0 && last.joined === 1 && last.machined === 1);
      const same = snapshots.reverse().filter(([p, was]) => { yard.seek(p, pass); read(); return look() !== was; });
      say('rewinding gives the same picture', same.length === 0, snapshots.length + ' poses');

      const face = layout.receiver.position, out3 = new THREE.Vector3(0, 0, 1).applyQuaternion(layout.receiver.quaternion);
      yard.seek(1, pass); read();
      const gap = where.clone().sub(face).dot(out3) - layout.size[2] / 2, aside = where.clone().sub(face).addScaledVector(out3, -where.clone().sub(face).dot(out3)).length();
      const done = yard.seek(1, pass);
      say('the module seats on the supplied anchor', Math.abs(gap) < 1e-6 && aside < 1e-6 && done.installed && done.heldBy.join() === 'receiver');
      const refused = [undefined, {}, { inspection: 'fail' }, { inspection: 'unchecked' }, { inspection: true }, { inspection: 'PASS' }].every(state =>
        [0.82, 0.83, 0.9, 1].every(p => { const s = yard.seek(p, state); read(); return !s.installed && s.progress <= yard.gate && s.heldBy.join() === 'carrier' && where.clone().sub(face).dot(out3) - layout.size[2] / 2 > 1; }));
      say('without a pass the module waits off the anchor', refused);
      const held = yard.seek(1, { inspection: 'fail' }); read(); before.copy(where);
      yard.seek(held.progress, pass); read();
      say('a later pass continues from the wait', held.held && where.distanceTo(before) < 1e-9);
      return out;
    }, layout);
    for (const [what, ok, detail] of results) report(`${layout}: ${what}`, ok, detail);
  }

  const life = await page.evaluate(() => {
    const { THREE, RoomEnvironment, build, createYardHandling, standIn, LAYOUTS } = window.T;
    const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(devicePixelRatio); renderer.setSize(innerWidth, innerHeight); renderer.setClearColor(0x07090c); renderer.toneMapping = THREE.ACESFilmicToneMapping;
    document.body.append(renderer.domElement);
    const made = build('near'), { scene, payload, yard } = made, camera = new THREE.PerspectiveCamera(35, innerWidth / innerHeight, 0.1, 500);
    scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.35;
    scene.add(new THREE.HemisphereLight(0xb8c4d0, 0x1a1d22, 0.9)); const sun = new THREE.DirectionalLight(0xfff4e6, 2.2); sun.position.set(0.4, 0.8, 0.7); scene.add(sun);
    const person = new THREE.Mesh(new THREE.CapsuleGeometry(0.25, 1.3, 6, 12), new THREE.MeshStandardMaterial({ color: 0xe6edf5 })); person.position.set(-1.7, -1.9, 2.2); scene.add(person);
    yard.group.removeFromParent(); scene.add(payload); camera.position.set(2, 9, 36); camera.lookAt(1, 1, 0); scene.traverse(o => { o.frustumCulled = false; }); renderer.render(scene, camera);
    const baseline = renderer.info.memory.geometries;
    scene.add(yard.group); yard.group.getObjectByName('YARD_HANDLING_PAYLOAD').add(payload);
    window.draw = (progress, from, to, inspection) => { yard.seek(progress, { inspection }); camera.position.set(...from); camera.lookAt(...to); renderer.render(scene, camera); return renderer.info.render; };
    const cost = { ...window.draw(0.35, [-3, 8, 34], [1, 0, 0], 'pass') };
    window.finish = () => {
      yard.dispose(); renderer.render(scene, camera);
      const after = renderer.info.memory.geometries;
      const bare = build('far'); bare.yard.dispose(); const start = bare.payload.position.toArray().join();
      const fresh = standIn([1, 1, 1]), holder = new THREE.Group(); holder.add(fresh);
      const second = createYardHandling(THREE, { ...LAYOUTS.near, payload: fresh }); second.seek(0.9, { inspection: 'pass' }); second.dispose();
      return { baseline, after, returned: fresh.parent === holder && fresh.position.toArray().join() === '3,2,1' && fresh.quaternion.w === 1 && start === '3,2,1', detached: yard.group.parent === null };
    };
    return { calls: cost.calls, triangles: cost.triangles };
  });
  report('whole scene stays light', life.calls <= 100 && life.triangles < 60000, `${life.calls} draw calls, ${life.triangles} triangles`);
  if (pictures) {
    mkdirSync(pictures, { recursive: true });
    const station = [[-1, 2.5, 11], [-4.6, -0.5, 0]], wide = [[6, 14, 58], [0.5, 2.5, 0]], cargo = [[5, 3, 14], [1.6, -0.6, 1.5]], anchor = [[13, 3.5, 11], [6.6, 0, -1]];
    for (const [name, progress, view, inspection] of [['1_open', 0, wide], ['2_joining', 0.095, station], ['3_machining', 0.38, station], ['4_grip', 0.6, cargo], ['5_carry', 0.73, wide],
      ['6_waiting', 1, anchor, 'unchecked'], ['7_fasten', 0.92, anchor, 'pass'], ['8_done', 1, anchor, 'pass']]) {
      await page.evaluate(([p, v, i]) => { window.draw(p, ...v, i); }, [progress, view, inspection]);
      await page.screenshot({ path: join(pictures, `${name}.png`), timeout: 120000 });
    }
  }
  const end = await page.evaluate(() => window.finish());
  report('dispose frees every geometry and hands the module back', end.after === end.baseline && end.returned && end.detached, `${end.baseline} before, ${end.after} after`);
  report('no page errors', errors.length === 0, errors.join(' | '));
} finally {
  await browser.close();
  server.close();
  rmSync(vendor, { recursive: true, force: true });
}
process.exitCode = failed ? 1 : 0;
