import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshoptDecoder } from 'meshopt';

const FRAME_MARGIN = 1.08;
const ACTIVE_AFTER_CHANGE_MS = 1500;
const MAX_PIXEL_RATIO = 2;
const VIEW_DIRECTIONS = {
  three_quarter: new THREE.Vector3(0.75, 0.45, 0.85),
  bow: new THREE.Vector3(1, 0.35, 0.6),
  stern: new THREE.Vector3(-1, 0.35, 0.6),
  ring: new THREE.Vector3(0.3, 0.4, 1),
};

const manifest = JSON.parse(document.getElementById('manifest').textContent);
const stage = document.getElementById('stage');
const canvas = document.getElementById('view');
const status = document.getElementById('status');
const review = window.wayfarerReview = { ready: false, error: null, integrity: null, view: null, draws: 0, manifest, live: null };

function fail(state, message, error) {
  review.error = state;
  review.detail = String(error ?? '');
  status.textContent = message;
  status.classList.add('error');
  status.hidden = false;
  document.body.dataset.state = state;
  document.getElementById('identity').open = true;
}

function base64Bytes(text) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(text);
  const binary = atob(text);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return bytes;
}

async function embeddedModel(id) {
  const gzipped = new Blob([base64Bytes(document.getElementById(id).textContent.trim())]);
  return new Uint8Array(await new Response(gzipped.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
}

async function sha256Hex(bytes) {
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

async function compareWithLive() {
  const live = document.getElementById('live');
  try {
    const release = await fetch(`${manifest.live_url}release.json`, { cache: 'no-store' }).then((r) => r.json());
    const id = release.model?.identity?.id ?? 'not named';
    review.live = { id, revision: release.git_revision };
    const same = id === manifest.candidate.id;
    live.textContent = `LIVE now shows ${id} (${(release.git_revision ?? '').slice(0, 7)}): ${same ? 'the same geometry as this candidate' : 'a different model from this candidate'}.`;
  } catch (error) {
    review.live = { error: String(error) };
    live.textContent = 'LIVE not checked (offline or blocked); the RELEASED line above is the main branch this candidate was built against.';
  }
}

function findByName(root, pattern) {
  let found = null;
  root.traverse((object) => { if (!found && pattern.test(object.name)) found = object; });
  return found;
}

function start(models) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, logarithmicDepthBuffer: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, MAX_PIXEL_RATIO));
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
  controls.zoomToCursor = true;
  let activeUntilMs = 0;
  const wake = () => { activeUntilMs = performance.now() + ACTIVE_AFTER_CHANGE_MS; };
  controls.addEventListener('change', wake);
  const regions = {};
  let shipRadiusM = 1;

  function frame(box, direction) {
    const towards = direction.clone().normalize();
    const centre = box.getCenter(new THREE.Vector3());
    const right = new THREE.Vector3().crossVectors(camera.up, towards).normalize();
    const up = new THREE.Vector3().crossVectors(towards, right).normalize();
    let halfWidth = 0, halfHeight = 0, depth = 0;
    for (let corner = 0; corner < 8; corner++) {
      const offset = new THREE.Vector3(
        corner & 1 ? box.max.x : box.min.x, corner & 2 ? box.max.y : box.min.y, corner & 4 ? box.max.z : box.min.z,
      ).sub(centre);
      halfWidth = Math.max(halfWidth, Math.abs(offset.dot(right)));
      halfHeight = Math.max(halfHeight, Math.abs(offset.dot(up)));
      depth = Math.max(depth, offset.dot(towards));
    }
    const halfVertical = THREE.MathUtils.degToRad(camera.fov) / 2;
    const halfHorizontal = Math.atan(Math.tan(halfVertical) * camera.aspect);
    const distance = FRAME_MARGIN * Math.max(halfHeight / Math.tan(halfVertical), halfWidth / Math.tan(halfHorizontal)) + depth;
    camera.position.copy(centre).addScaledVector(towards, distance);
    controls.target.copy(centre);
    controls.minDistance = shipRadiusM * 0.02;
    controls.maxDistance = shipRadiusM * 8;
    camera.near = Math.max(0.05, distance / 400);
    camera.far = distance + shipRadiusM * 6;
    camera.updateProjectionMatrix();
    controls.enableDamping = false;
    controls.update();
    controls.enableDamping = true;
    wake();
  }

  function show(name) {
    const view = manifest.views[name];
    frame(regions[name], VIEW_DIRECTIONS[name]);
    review.view = name;
    for (const button of document.querySelectorAll('[data-view]')) button.setAttribute('aria-pressed', String(button.dataset.view === name));
  }
  for (const button of document.querySelectorAll('[data-view]')) button.addEventListener('click', () => show(button.dataset.view));

  function resize() {
    const { clientWidth: width, clientHeight: height } = stage;
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    wake();
  }
  new ResizeObserver(resize).observe(stage);

  renderer.setAnimationLoop((nowMs) => {
    controls.update();
    if (!review.ready || nowMs > activeUntilMs) return;
    renderer.render(scene, camera);
    review.draws++;
  });

  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const read = (bytes) => loader.parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '');
  Promise.all(models.map(read)).then(([gltf, insides]) => {
    if (insides) gltf.scene.add(insides.scene);
    const hidden = new Set(manifest.hidden_nodes);
    gltf.scene.traverse((object) => {
      if (hidden.has(object.name)) object.visible = false;
      if (object.isMesh) for (const material of [].concat(object.material)) material.side = THREE.DoubleSide;
    });
    scene.add(gltf.scene);
    gltf.scene.updateMatrixWorld(true);
    const ship = new THREE.Box3().setFromObject(gltf.scene);
    review.regionsFound = {};
    for (const [name, view] of Object.entries(manifest.views)) {
      const pattern = view.region && new RegExp(view.region);
      const assembly = pattern && findByName(gltf.scene, pattern);
      regions[name] = assembly ? new THREE.Box3().setFromObject(assembly) : ship;
      if (pattern) review.regionsFound[name] = !!assembly;
    }
    shipRadiusM = ship.getSize(new THREE.Vector3()).length() / 2;
    review.model = gltf.scene;
    review.camera = () => [...camera.position.toArray(), ...controls.target.toArray()];
    resize();
    review.ready = true;
    show('three_quarter');
    renderer.render(scene, camera);
    status.hidden = true;
    document.body.dataset.state = 'ready';
  }).catch((error) => fail('load', 'The candidate model could not be read.', error));
}

async function main() {
  const expected = [['glb', manifest.glb], ...(manifest.insides ? [['insides', manifest.insides]] : [])];
  const models = await Promise.all(expected.map(([id]) => embeddedModel(id)));
  if (!crypto.subtle) {
    review.integrity = 'unchecked';
    return fail('integrity-unchecked', 'This browser cannot check the model against its record here, so the candidate is not shown.', 'no crypto.subtle');
  }
  const digests = await Promise.all(models.map(sha256Hex));
  const wrong = expected.findIndex(([, record], i) => record.sha256 !== digests[i]);
  const sha = digests[Math.max(wrong, 0)];
  review.integrity = wrong < 0 ? 'match' : 'mismatch';
  if (review.integrity === 'mismatch') {
    document.getElementById('integrity').textContent = `ASSET MISMATCH: the embedded model is ${sha.slice(0, 12)}, the record names ${expected[wrong][1].sha256.slice(0, 12)}.`;
    return fail('mismatch', 'The model in this file is not the one this candidate names. It is not shown; build the review again from the candidate revision.', sha);
  }
  document.getElementById('integrity').textContent = `Model checked: SHA-256 ${sha.slice(0, 12)} as recorded.`;
  try {
    start(models);
  } catch (error) {
    fail('webgl', 'This browser cannot show 3D here.', error);
  }
}

compareWithLive();
main().catch((error) => fail('load', 'The candidate model could not be read.', error));
