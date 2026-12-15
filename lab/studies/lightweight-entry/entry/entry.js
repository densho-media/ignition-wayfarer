// Lightweight first view (lab study #128, not the site): the pinned production ship as one meshopt GLB, orbit and zoom, and links into
// the existing Godot experiences. Nothing of the Godot engine, its packs or the EVA loads until the visitor follows a link.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const query = new URLSearchParams(location.search);
const drawEveryFrame = query.has('diag');
const maxPixelRatio = Number(query.get('dpr') || 2);
const startedMs = performance.now();
const entry = window.__entry = { ready_ms: null, first_interaction_ms: null, draws: 0, frame_ms: [], error: null, ship: null, renderer: null };

const canvas = document.getElementById('view');
const stage = document.getElementById('stage');
const status = document.getElementById('status');
const hint = document.getElementById('hint');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, logarithmicDepthBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, maxPixelRatio));
renderer.toneMapping = THREE.ACESFilmicToneMapping;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x07090c);
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.35;
scene.add(new THREE.HemisphereLight(0xb8c4d0, 0x1a1d22, 0.9));
const sun = new THREE.DirectionalLight(0xfff4e6, 2.2);
sun.position.set(0.6, 0.8, 0.5);
const fill = new THREE.DirectionalLight(0x8aa4c0, 0.5);
fill.position.set(-0.7, -0.3, -0.6);
scene.add(sun, fill);

const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 10000);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.12;
controls.enablePan = false;
controls.zoomToCursor = true;

const THREE_QUARTER_DIRECTION = new THREE.Vector3(0.75, 0.45, 0.85).normalize();
let shipRadiusM = 1;

function fitShip(box) {
  const centre = box.getCenter(new THREE.Vector3());
  const right = new THREE.Vector3().crossVectors(camera.up, THREE_QUARTER_DIRECTION).normalize();
  const up = new THREE.Vector3().crossVectors(THREE_QUARTER_DIRECTION, right).normalize();
  let halfWidth = 0, halfHeight = 0, depth = 0;
  for (let i = 0; i < 8; i++) {
    const corner = new THREE.Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).sub(centre);
    halfWidth = Math.max(halfWidth, Math.abs(corner.dot(right)));
    halfHeight = Math.max(halfHeight, Math.abs(corner.dot(up)));
    depth = Math.max(depth, corner.dot(THREE_QUARTER_DIRECTION));
  }
  const halfVertical = THREE.MathUtils.degToRad(camera.fov) / 2;
  const halfHorizontal = Math.atan(Math.tan(halfVertical) * camera.aspect);
  const distance = 1.08 * Math.max(halfHeight / Math.tan(halfVertical), halfWidth / Math.tan(halfHorizontal)) + depth;
  camera.position.copy(centre).addScaledVector(THREE_QUARTER_DIRECTION, distance);
  controls.target.copy(centre);
  controls.minDistance = shipRadiusM * 0.15;
  controls.maxDistance = distance * 3;
  camera.near = Math.max(0.05, distance / 200);
  camera.far = distance + shipRadiusM * 4;
  camera.updateProjectionMatrix();
}

function openCameraBookmark() {
  const values = /cam=([-\d.,e]+)/.exec(location.hash)?.[1].split(',').map(Number);
  if (!values || values.length !== 6 || !values.every(Number.isFinite)) return;
  camera.position.set(values[0], values[1], values[2]);
  controls.target.set(values[3], values[4], values[5]);
}

let activeUntilMs = 0;
const ACTIVE_AFTER_CHANGE_MS = 1500;
function wake() { activeUntilMs = performance.now() + ACTIVE_AFTER_CHANGE_MS; }
controls.addEventListener('change', wake);

function resize() {
  const { clientWidth: width, clientHeight: height } = stage;
  renderer.setSize(width, height, false);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  wake();
}
new ResizeObserver(resize).observe(stage);

let lastFrameMs = performance.now();
renderer.setAnimationLoop((nowMs) => {
  const moving = controls.update();
  if (!entry.ship || (!drawEveryFrame && !moving && nowMs > activeUntilMs)) { lastFrameMs = nowMs; return; }
  renderer.render(scene, camera);
  entry.draws++;
  entry.frame_ms.push(nowMs - lastFrameMs);
  if (entry.frame_ms.length > 600) entry.frame_ms.shift();
  lastFrameMs = nowMs;
});

function markFirstInteraction() {
  if (entry.ready_ms !== null && entry.first_interaction_ms === null) entry.first_interaction_ms = Math.round(performance.now() - startedMs);
}
canvas.addEventListener('pointerdown', markFirstInteraction);
canvas.addEventListener('wheel', markFirstInteraction, { passive: true });

function megabytes(bytes) { return (bytes / 1e6).toFixed(1); }

async function load() {
  const ship = await fetch('ship.json', { cache: 'no-store' }).then((r) => r.json());
  document.getElementById('model-id').textContent = ship.model_identity;
  const total = ship.glb_gzip_bytes;
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const gltf = await loader.loadAsync(ship.glb_file, (e) => {
    status.textContent = `Loading the ship… ${Math.min(99, Math.round(100 * e.loaded / (ship.glb_bytes || e.loaded)))} %`;
  });
  const driveEffectsOff = new Set(ship.hidden_nodes || []);
  gltf.scene.traverse((o) => {
    if (driveEffectsOff.has(o.name)) o.visible = false;
    if (o.isMesh) for (const m of [].concat(o.material)) m.side = THREE.DoubleSide;
  });
  scene.add(gltf.scene);
  const box = new THREE.Box3().setFromObject(gltf.scene);
  shipRadiusM = box.getSize(new THREE.Vector3()).length() / 2;
  resize();
  fitShip(box);
  openCameraBookmark();
  controls.update();
  status.hidden = true;
  hint.hidden = false;
  if (ship.handoff?.interior_gzip_bytes) {
    document.getElementById('cost').textContent =
      `This view: ${megabytes(total + ship.page_gzip_bytes)} MB. Walking inside downloads about ${megabytes(ship.handoff.interior_gzip_bytes)} MB more, once.`;
  }
  entry.ship = { glb_file: ship.glb_file, meshes: 0, triangles: 0 };
  gltf.scene.traverse((o) => { if (o.isMesh) { entry.ship.meshes++; entry.ship.triangles += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; } });
  wake();
  renderer.render(scene, camera);
  entry.renderer = { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, geometries: renderer.info.memory.geometries };
  entry.ready_ms = Math.round(performance.now() - startedMs);
  window.__entry.camera = () => [...camera.position.toArray(), ...controls.target.toArray()];
}

load().catch((err) => {
  entry.error = String(err);
  status.textContent = 'The ship could not be loaded. The full experiences below still work.';
});
