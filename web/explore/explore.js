import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshoptDecoder } from './vendor/meshopt_decoder.module.js';
import { patchShield } from '../viewer/shield.js';
import { batchStaticMeshes } from './batch.js';

const THREE_QUARTER_DIRECTION = new THREE.Vector3(0.75, 0.45, 0.85).normalize();
const PORTRAIT_ELEVATION_RAD = THREE.MathUtils.degToRad(40);
const PORTRAIT_AZIMUTHS_RAD = [20, 25, 30, 35, 40, 45, 50].map(THREE.MathUtils.degToRad);
const BATCH_CELL_M = 40;
const FRAME_MARGIN = 1.08;
const ACTIVE_AFTER_CHANGE_MS = 1500;
const KEY_TURN_RAD = THREE.MathUtils.degToRad(6);
const KEY_ZOOM_FACTOR = 1.15;
const MAX_PIXEL_RATIO = 2;
const STILL_POSE_FRACTION = 1e-6;

const stage = document.getElementById('stage');
const canvas = document.getElementById('view');
const status = document.getElementById('status');
const hint = document.getElementById('hint');
const fullViewer = document.getElementById('go-full');
const explore = window.wayfarerExplore = { ready: false, error: null, model: null, draws: 0, startedMs: performance.now(), readyMs: null };

function fail(message, error) {
  explore.error = String(error);
  status.textContent = message;
  status.classList.add('error');
  status.hidden = false;
}

function megabytes(bytes) {
  return (bytes / 1e6).toFixed(1);
}

function describeCosts(build) {
  const cost = document.getElementById('cost');
  const walk = build.wire?.walk_gzip_bytes;
  cost.textContent = walk
    ? `This view: about ${megabytes(build.wire.view_gzip_bytes)} MB. Walking inside or going outside downloads about ${megabytes(walk)} MB more, once, when you press Start.`
    : `This view: about ${megabytes(build.wire.view_gzip_bytes)} MB. The walk and the spacewalk are not part of this build.`;
  const model = document.getElementById('model');
  const identity = build.model_identity;
  model.textContent = identity.release_build ? `MODEL · ${identity.id}` : `CANDIDATE · not released · ${identity.id} · ${build.git_revision?.slice(0, 7) ?? ''}`;
  model.classList.toggle('candidate', !identity.release_build);
  model.hidden = false;
}

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, logarithmicDepthBuffer: true });
} catch (error) {
  fail('This browser cannot show 3D here. The picture shows the ship, and every link below still works.', error);
}

if (renderer) {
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
  controls.enablePan = false;
  controls.zoomToCursor = true;

  let shipBox = null;
  let shipRadiusM = 1;
  let activeUntilMs = 0;
  const wake = () => { activeUntilMs = performance.now() + ACTIVE_AFTER_CHANGE_MS; };
  const drawnPosition = new THREE.Vector3(Infinity, 0, 0);
  const drawnQuaternion = new THREE.Quaternion();

  function cameraMovedSinceDrawn() {
    return camera.position.distanceTo(drawnPosition) > shipRadiusM * STILL_POSE_FRACTION
      || 1 - Math.abs(camera.quaternion.dot(drawnQuaternion)) > STILL_POSE_FRACTION;
  }

  function updateWithoutDamping() {
    controls.enableDamping = false;
    controls.update();
    controls.enableDamping = true;
  }

  function framingDistance(direction, centre) {
    const right = new THREE.Vector3().crossVectors(camera.up, direction).normalize();
    const up = new THREE.Vector3().crossVectors(direction, right).normalize();
    let halfWidth = 0, halfHeight = 0, depth = 0;
    for (let corner = 0; corner < 8; corner++) {
      const offset = new THREE.Vector3(
        corner & 1 ? shipBox.max.x : shipBox.min.x, corner & 2 ? shipBox.max.y : shipBox.min.y, corner & 4 ? shipBox.max.z : shipBox.min.z,
      ).sub(centre);
      halfWidth = Math.max(halfWidth, Math.abs(offset.dot(right)));
      halfHeight = Math.max(halfHeight, Math.abs(offset.dot(up)));
      depth = Math.max(depth, offset.dot(direction));
    }
    const halfVertical = THREE.MathUtils.degToRad(camera.fov) / 2;
    const halfHorizontal = Math.atan(Math.tan(halfVertical) * camera.aspect);
    return FRAME_MARGIN * Math.max(halfHeight / Math.tan(halfVertical), halfWidth / Math.tan(halfHorizontal)) + depth;
  }

  function portraitDirections() {
    return PORTRAIT_AZIMUTHS_RAD.map((azimuth) => new THREE.Vector3(
      Math.cos(PORTRAIT_ELEVATION_RAD) * Math.cos(azimuth), Math.sin(PORTRAIT_ELEVATION_RAD), Math.cos(PORTRAIT_ELEVATION_RAD) * Math.sin(azimuth)));
  }

  function closestFraming(centre) {
    const candidates = camera.aspect < 1 ? [THREE_QUARTER_DIRECTION, ...portraitDirections()] : [THREE_QUARTER_DIRECTION];
    return candidates.map((direction) => ({ direction, distance: framingDistance(direction, centre) }))
      .reduce((best, next) => (next.distance < best.distance ? next : best));
  }

  function frameShip() {
    const centre = shipBox.getCenter(new THREE.Vector3());
    const { direction, distance } = closestFraming(centre);
    camera.position.copy(centre).addScaledVector(direction, distance);
    controls.target.copy(centre);
    controls.minDistance = shipRadiusM * 0.15;
    controls.maxDistance = distance * 3;
    camera.near = Math.max(0.05, distance / 200);
    camera.far = distance + shipRadiusM * 4;
    camera.updateProjectionMatrix();
    updateWithoutDamping();
  }

  function openCameraBookmark() {
    const values = /cam=([-\d.,e]+)/.exec(location.hash)?.[1].split(',').map(Number);
    if (!values || values.length !== 6 || !values.every(Number.isFinite)) return;
    camera.position.set(values[0], values[1], values[2]);
    controls.target.set(values[3], values[4], values[5]);
    updateWithoutDamping();
  }

  function carryPoseToFullViewer() {
    const metres = (v) => v.toArray().map((x) => +x.toFixed(2)).join(',');
    fullViewer.href = `../viewer/#cam=${metres(camera.position)},${metres(controls.target)}`;
  }

  function orbitBy(azimuthRad, polarRad) {
    const spherical = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target));
    spherical.theta += azimuthRad;
    spherical.phi = THREE.MathUtils.clamp(spherical.phi + polarRad, 0.01, Math.PI - 0.01);
    camera.position.copy(controls.target).add(new THREE.Vector3().setFromSpherical(spherical));
    updateWithoutDamping();
  }

  function zoomBy(factor) {
    const offset = camera.position.clone().sub(controls.target);
    offset.setLength(THREE.MathUtils.clamp(offset.length() * factor, controls.minDistance, controls.maxDistance));
    camera.position.copy(controls.target).add(offset);
    updateWithoutDamping();
  }

  const KEY_ACTIONS = {
    ArrowLeft: () => orbitBy(-KEY_TURN_RAD, 0),
    ArrowRight: () => orbitBy(KEY_TURN_RAD, 0),
    ArrowUp: () => orbitBy(0, -KEY_TURN_RAD),
    ArrowDown: () => orbitBy(0, KEY_TURN_RAD),
    '+': () => zoomBy(1 / KEY_ZOOM_FACTOR),
    '=': () => zoomBy(1 / KEY_ZOOM_FACTOR),
    '-': () => zoomBy(KEY_ZOOM_FACTOR),
    Home: frameShip,
  };

  function hideHint() {
    hint.hidden = true;
  }

  canvas.addEventListener('keydown', (event) => {
    const action = shipBox && KEY_ACTIONS[event.key];
    if (!action || event.altKey || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    hideHint();
    action();
    wake();
  });
  canvas.addEventListener('pointerdown', hideHint);
  canvas.addEventListener('wheel', hideHint, { passive: true });
  controls.addEventListener('change', wake);
  for (const type of ['pointerdown', 'focus', 'click']) fullViewer.addEventListener(type, () => { if (shipBox) carryPoseToFullViewer(); });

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
    if (!explore.model) return;
    if (cameraMovedSinceDrawn()) wake();
    if (nowMs > activeUntilMs) return;
    renderer.render(scene, camera);
    drawnPosition.copy(camera.position);
    drawnQuaternion.copy(camera.quaternion);
    explore.draws++;
  });
  addEventListener('pagehide', () => { renderer.setAnimationLoop(null); renderer.dispose(); renderer.forceContextLoss(); });

  async function load() {
    const build = await fetch('build.json', { cache: 'no-store' }).then((response) => {
      if (!response.ok) throw new Error(`build.json: HTTP ${response.status}`);
      return response.json();
    });
    describeCosts(build);
    const shieldGlsl = build.shield_file && fetch(build.shield_file).then((response) => (response.ok ? response.text() : null)).catch(() => null);
    const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(build.glb_file, (progress) => {
      status.textContent = `Loading the ship… ${Math.min(99, Math.round(100 * progress.loaded / build.glb_bytes))} %`;
    });
    const driveEffects = new Set(build.hidden_nodes);
    gltf.scene.traverse((object) => {
      if (driveEffects.has(object.name)) object.visible = false;
      if (object.isMesh) for (const material of [].concat(object.material)) material.side = THREE.DoubleSide;
    });
    explore.shieldMaterials = patchShield(gltf.scene, build.shield, shieldGlsl ? await shieldGlsl : null);
    const batchStartedMs = performance.now();
    explore.batches = batchStaticMeshes(gltf.scene, driveEffects, BATCH_CELL_M);
    explore.batchMs = Math.round(performance.now() - batchStartedMs);
    scene.add(gltf.scene);
    shipBox = new THREE.Box3().setFromObject(gltf.scene);
    shipRadiusM = shipBox.getSize(new THREE.Vector3()).length() / 2;
    resize();
    frameShip();
    openCameraBookmark();
    renderer.render(scene, camera);
    explore.model = gltf.scene;
    explore.renderer = { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, ...renderer.info.memory };
    explore.camera = () => [...camera.position.toArray(), ...controls.target.toArray()];
    explore.readyMs = Math.round(performance.now() - explore.startedMs);
    explore.ready = true;
    stage.classList.add('drawn');
    status.hidden = true;
    hint.hidden = false;
    wake();
  }

  load().catch((error) => fail('The ship could not be loaded here. The picture shows it, and every link below still works.', error));
}
