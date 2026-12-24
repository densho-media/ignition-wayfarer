// Usage: node tests/yard_frame_view.mjs <three package folder> <output folder> [built site folder]
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { extname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const [threeFolder, outFolder, siteFolder] = process.argv.slice(2).map(p => resolve(p));
const webFolder = fileURLToPath(new URL('../web/', import.meta.url));
const TYPES = { '.js': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.html': 'text/html' };
const PAGE = `<!doctype html><style>body{margin:0;background:#05070b}canvas{display:block}</style><canvas></canvas>
<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { createYardFrame } from '/web/engineering/yard-frame.js';
const renderer = new THREE.WebGLRenderer({ canvas: document.querySelector('canvas'), antialias: true, logarithmicDepthBuffer: true, preserveDrawingBuffer: true });
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.setClearColor(0x07090c);
const scene = new THREE.Scene();
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.35;
scene.add(new THREE.HemisphereLight(0xb8c4d0, 0x1a1d22, 0.9));
const sun = new THREE.DirectionalLight(0xfff4e6, 2.2); sun.position.set(0.6, 0.8, 0.5); scene.add(sun);
let ship, yard, followed;
const dims = box => ({ min: box.min.toArray(), max: box.max.toArray() });
function standIn({ min, max }) {
  const g = new THREE.Group(), m = new THREE.MeshStandardMaterial({ color: 0x9aa4ae, roughness: 0.6 });
  const r = Math.min(max[1] - min[1], max[2] - min[2]) / 2, L = max[0] - min[0], c = min.map((v, i) => (v + max[i]) / 2);
  for (const [radius, length, x] of [[r * 0.3, L * 0.95, c[0]], [r, L * 0.03, max[0] - L * 0.05]]) {
    const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, length, 40), m);
    mesh.rotation.z = Math.PI / 2; mesh.position.set(x, c[1], c[2]); g.add(mesh);
  }
  return g;
}
async function realShip() {
  const build = await (await fetch('/site/viewer/build.json')).json();
  const draco = new DRACOLoader().setDecoderPath('/site/viewer/vendor/three/draco/');
  const packed = await (await fetch('/site/viewer/' + build.nodes_file)).json();
  const g = (await new GLTFLoader().setDRACOLoader(draco).loadAsync('/site/viewer/' + build.glb_file)).scene;
  const drive = await (await fetch('/site/viewer/' + build.drive_file)).json();
  const effects = new Set(Object.values(drive.nodes).flat());
  const brow = new THREE.Box3(), focus = new THREE.Box3(), fixtures = [];
  g.traverse(o => { if (effects.has(o.name)) o.visible = false; const id = packed.nodes[o.name]?.[0] ?? '';
    if (/^Brow_/.test(id)) brow.expandByObject(o);
    if (id === 'Brow_Panel_Fixtures_02') { focus.expandByObject(o); o.traverse(m => m.isMesh && fixtures.push(m)); } });
  return { g, brow, focus, fixtures };
}
window.setShip = async (sample) => {
  yard?.dispose(); ship?.removeFromParent();
  let brow, focus, bounds = sample.bounds;
  followed = [];
  if (sample.real) {
    const real = await realShip(); ship = real.g; ship.updateMatrixWorld(true);
    const box = new THREE.Box3(), part = new THREE.Box3();
    ship.traverseVisible(o => { if (o.isMesh) box.union(part.setFromObject(o)); });
    bounds = dims(box); brow = real.brow.isEmpty() ? undefined : dims(real.brow); focus = dims(real.focus); followed = real.fixtures;
  } else ship = standIn(bounds);
  yard = createYardFrame(THREE, { bounds, brow, focus });
  scene.add(ship, yard.group); scene.updateMatrixWorld(true);
  return { bounds, brow, focus };
};
window.shoot = ({ width, height, view, progress = 0.5, fov = 35 }) => {
  renderer.setPixelRatio(1); renderer.setSize(width, height);
  const camera = new THREE.PerspectiveCamera(fov, width / height, 0.1, 100000);
  yard.seek(progress, { outline: view !== 'gallery' });
  if (view === 'whole') {
    const pose = yard.framing({ fov_deg: fov, aspect: width / height });
    camera.position.set(...pose.position); camera.lookAt(...pose.target);
  } else if (view === 'walkway' || view === 'worksite') {
    const a = yard.anchors.observation[view]; camera.position.copy(a.position);
    camera.lookAt(a.position.clone().add(new THREE.Vector3(0, 0, 1).applyQuaternion(a.quaternion)));
  } else if (view === 'worksite-outside') {
    const p = yard.anchors.observation.worksite.position;
    camera.position.copy(p).add(new THREE.Vector3(-13, 9, 17)); camera.lookAt(p.x + 5, p.y - 4, p.z + 3);
  } else {
    const p = yard.group.getObjectByName('yard-frame:gallery').position;
    camera.position.copy(p).add(new THREE.Vector3(9, 5, -24)); camera.lookAt(p.x, p.y - 1, p.z);
  }
  renderer.render(scene, camera);
  const withShip = { ...renderer.info.render };
  ship.visible = false; renderer.render(scene, camera);
  const frameOnly = { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
  ship.visible = true; renderer.render(scene, camera);
  return { calls: withShip.calls, frameOnly };
};
window.sightToPart = () => {
  if (!followed.length) return null;
  const eye = yard.anchors.observation.worksite.position, ray = new THREE.Raycaster(), v = new THREE.Vector3();
  const targets = [], solids = [];
  for (const m of followed) for (let i = 0; i < m.geometry.attributes.position.count; i += 7) targets.push(v.fromBufferAttribute(m.geometry.attributes.position, i).applyMatrix4(m.matrixWorld).clone());
  scene.traverseVisible(o => { if (o.isMesh && !followed.includes(o)) { for (const mat of [].concat(o.material)) mat.side = THREE.DoubleSide; solids.push(o); } });
  const seen = targets.filter(t => { ray.set(eye, v.subVectors(t, eye).normalize()); ray.far = eye.distanceTo(t) - 0.05; return !ray.intersectObjects(solids, false).length; });
  return { sampled: targets.length, seen: seen.length, nearest_m: Math.min(...targets.map(t => t.distanceTo(eye))) };
};
window.lifecycle = () => {
  const before = renderer.info.memory.geometries, state = p => { yard.seek(p); return JSON.stringify(yard.group.children.filter(c => c.isInstancedMesh).map(c => [...c.instanceMatrix.array])); };
  const a = state(0.95), b = state(0.2), again = state(0.95);
  yard.dispose(); renderer.render(scene, new THREE.PerspectiveCamera());
  return { seek_repeats: a === again, seek_moves: a !== b, geometries_freed: before - renderer.info.memory.geometries, detached: !yard.group.parent };
};
window.ready = true;
</script>`;
const roots = { '/three/': threeFolder, '/web/': webFolder, '/site/': siteFolder };
const server = createServer((request, response) => {
  const path = decodeURIComponent(request.url.split('?')[0]);
  if (path === '/') return response.writeHead(200, { 'content-type': 'text/html' }).end(PAGE);
  const root = Object.keys(roots).find(r => path.startsWith(r) && roots[r]);
  const file = root && join(roots[root], path.slice(root.length));
  if (!file || !file.startsWith(roots[root]) || !existsSync(file)) return response.writeHead(404).end();
  response.writeHead(200, { 'content-type': TYPES[extname(file)] ?? 'application/octet-stream' }).end(readFileSync(file));
}).listen(0, '127.0.0.1');
await new Promise(done => server.once('listening', done));

const ships = {
  tender: { bounds: { min: [-30, -8, -11], max: [34, 12, 11] } },
  ...(siteFolder ? { wayfarer: { real: true } } : { wayfarer: { bounds: { min: [-200, -45.5, -45.5], max: [190, 45.5, 45.5] } } }),
};
const shots = [
  { name: 'phone', width: 390, height: 844, view: 'whole' }, { name: 'phone-walkway', width: 390, height: 844, view: 'walkway', fov: 60 },
  { name: 'desktop', width: 1280, height: 720, view: 'whole' }, { name: 'desktop-gallery', width: 1280, height: 720, view: 'gallery' },
  { name: 'desktop-worksite', width: 1280, height: 720, view: 'worksite-outside' },
  { name: 'phone-worksite', width: 390, height: 844, view: 'worksite', fov: 50 },
];
mkdirSync(outFolder, { recursive: true });
const browser = await chromium.launch();
const report = {};
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 860 } });
  const problems = [];
  page.on('pageerror', e => problems.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') problems.push(m.text()); });
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await page.waitForFunction(() => window.ready);
  for (const [ship, sample] of Object.entries(ships)) {
    report[ship] = { ship: await page.evaluate(s => window.setShip(s), sample) };
    report[ship].sight_to_part = await page.evaluate(() => window.sightToPart());
    for (const shot of shots) {
      report[ship][shot.name] = await page.evaluate(s => window.shoot(s), shot);
      const url = await page.evaluate(() => document.querySelector('canvas').toDataURL('image/png'));
      writeFileSync(join(outFolder, `${ship}-${shot.name}.png`), Buffer.from(url.split(',')[1], 'base64'));
    }
  }
  report.lifecycle = await page.evaluate(() => window.lifecycle());
  report.problems = problems;
} finally { await browser.close(); server.close(); }
console.log(JSON.stringify(report, null, 1));
